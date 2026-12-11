"""Deterministic dosage calculation module & Smart Measure Assistant.

Strictly enforces:
- Never calculate if selected use is not GREEN verified or formulation is uncertain.
- Handle ml/L, g/L, ml/tank, g/tank, ml/ha, g/ha separately.
- Never silently convert per-hectare dosage into ml/L.
- Only enable Smart Measure cap helper when calibrated_cap_ml is verified & recorded.
"""

from __future__ import annotations

import sqlite3
from typing import Optional

from .models import (
    CalculateDoseRequest,
    DosageCalculationResult,
    SourceReference,
    VerificationDecision,
)


SUPPORTED_UNITS = {"ml/L", "g/L", "ml/tank", "g/tank", "ml/ha", "g/ha"}


def _base_unit(dosage_unit: str) -> str:
    return "ml" if dosage_unit.startswith("ml") else "g"


def calculate_verified_dosage(
    conn: sqlite3.Connection,
    req: CalculateDoseRequest,
) -> DosageCalculationResult:
    # 1. Block calculation if formulation is uncertain or use is not GREEN verified.
    if not req.formulation_confirmed:
        return DosageCalculationResult(
            allowed=False,
            error_code="FORMULATION_UNCERTAIN",
            message_en="Dosage calculation blocked: product formulation is not confirmed.",
            message_kn="ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ತಡೆಯಲಾಗಿದೆ: ಔಷಧಿ ರೂಪವನ್ನು (Formulation) ದೃಢೀಕರಿಸಲಾಗಿಲ್ಲ.",
        )

    if req.verification_decision != VerificationDecision.GREEN:
        return DosageCalculationResult(
            allowed=False,
            error_code="USE_NOT_VERIFIED",
            message_en="Dosage calculation blocked: selected crop/pest use is not GREEN verified.",
            message_kn="ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ತಡೆಯಲಾಗಿದೆ: ಈ ಬೆಳೆ ಮತ್ತು ಕೀಟಕ್ಕೆ ಹಸಿರು ಅನುಮೋದನೆ ಇಲ್ಲ.",
        )

    product = conn.execute(
        "SELECT * FROM products WHERE id = ?", (req.product_id,)
    ).fetchone()
    approved_use = conn.execute(
        "SELECT * FROM approved_uses WHERE id = ? AND product_id = ?",
        (req.approved_use_id, req.product_id),
    ).fetchone()

    if product is None or approved_use is None:
        return DosageCalculationResult(
            allowed=False,
            error_code="RECORD_NOT_FOUND",
            message_en="Verified product or approved-use record could not be found.",
            message_kn="ಪರಿಶೀಲಿತ ಔಷಧಿ ಅಥವಾ ಬೆಳೆ ದಾಖಲೆ ಕಂಡುಬಂದಿಲ್ಲ.",
        )

    if bool(approved_use["is_prohibited"]) or approved_use["verification_status"] != "VERIFIED":
        return DosageCalculationResult(
            allowed=False,
            error_code="USE_PROHIBITED_OR_UNVERIFIED",
            message_en="Dosage calculation blocked: approved-use status is prohibited or unverified.",
            message_kn="ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ತಡೆಯಲಾಗಿದೆ: ಈ ಬಳಕೆ ನಿಷೇಧಿತ ಅಥವಾ ಅಪರಿಶೀಲಿತವಾಗಿದೆ.",
        )

    dosage_val: Optional[float] = approved_use["dosage_value"]
    dosage_unit: Optional[str] = approved_use["dosage_unit"]

    if dosage_val is None or not dosage_unit:
        return DosageCalculationResult(
            allowed=False,
            error_code="DOSAGE_MISSING",
            message_en="Dosage calculation blocked: verified dosage is missing in the database.",
            message_kn="ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ತಡೆಯಲಾಗಿದೆ: ಪರಿಶೀಲಿತ ಪ್ರಮಾಣ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ.",
        )

    if dosage_unit not in SUPPORTED_UNITS:
        return DosageCalculationResult(
            allowed=False,
            error_code="INCOMPATIBLE_UNIT",
            message_en=f"Dosage calculation blocked: unsupported or incompatible dosage unit '{dosage_unit}'.",
            message_kn=f"ಪ್ರಮಾಣ ಲೆಕ್ಕಾಚಾರ ತಡೆಯಲಾಗಿದೆ: '{dosage_unit}' ಘಟಕಕ್ಕೆ ಲೆಕ್ಕಾಚಾರ ಬೆಂಬಲ ಇಲ್ಲ.",
        )

    source_row = conn.execute(
        "SELECT * FROM sources WHERE id = ?", (approved_use["source_id"],)
    ).fetchone()
    source_ref = (
        SourceReference(
            source_id=source_row["id"],
            publisher=source_row["publisher"],
            document_title=source_row["document_title"],
            document_url=source_row["document_url"],
            publication_date=source_row["publication_date"],
            checked_at=source_row["checked_at"],
            document_version=source_row["document_version"],
        )
        if source_row
        else None
    )

    out_unit = _base_unit(dosage_unit)
    per_tank_qty: float
    total_qty: float
    formula_str: str

    if dosage_unit in ("ml/L", "g/L"):
        if req.tank_capacity_l is None:
            return DosageCalculationResult(
                allowed=False,
                error_code="MISSING_WATER_VOLUME",
                message_en="Please enter your sprayer tank capacity in litres.",
                message_kn="ದಯವಿಟ್ಟು ನಿಮ್ಮ ಸಿಂಪಡಣೆ ಟ್ಯಾಂಕ್ ಸಾಮರ್ಥ್ಯವನ್ನು (ಲೀಟರ್) ನಮೂದಿಸಿ.",
            )
        per_tank_qty = round(dosage_val * req.tank_capacity_l, 2)
        total_qty = round(per_tank_qty * req.tank_count, 2)
        formula_str = f"{dosage_val} {dosage_unit} × {req.tank_capacity_l} L = {per_tank_qty} {out_unit} per tank"

    elif dosage_unit in ("ml/tank", "g/tank"):
        per_tank_qty = round(dosage_val, 2)
        total_qty = round(per_tank_qty * req.tank_count, 2)
        formula_str = f"{dosage_val} {dosage_unit} × {req.tank_count} tank(s) = {total_qty} {out_unit}"

    elif dosage_unit in ("ml/ha", "g/ha"):
        # Per-hectare: require treated area AND spray water volume; NEVER silently convert to ml/L!
        req_water_ha = req.water_volume_l_per_ha or approved_use["water_volume_l_per_ha"]
        if req.treated_area_ha is None or req_water_ha is None:
            return DosageCalculationResult(
                allowed=False,
                error_code="MISSING_HECTARE_INPUTS",
                message_en="Per-hectare dosage requires both treated area (hectares) and spray water volume (L/ha). KrishiKavach does not silently convert per-hectare dosage into ml/L.",
                message_kn="ಪ್ರತಿ ಹೆಕ್ಟೇರ್ ಪ್ರಮಾಣಕ್ಕೆ ಜಮೀನಿನ ವಿಸ್ತೀರ್ಣ (ಹೆಕ್ಟೇರ್) ಮತ್ತು ನೀರಿನ ಪ್ರಮಾಣ (ಲೀ/ಹೆ) ಎರಡೂ ಅಗತ್ಯ. ಇದನ್ನು ಸ್ವಯಂಚಾಲಿತವಾಗಿ ml/L ಗೆ ಬದಲಾಯಿಸಲಾಗುವುದಿಲ್ಲ.",
            )
        total_qty = round(dosage_val * req.treated_area_ha, 2)
        total_water_l = round(req_water_ha * req.treated_area_ha, 2)
        if req.tank_capacity_l:
            tanks_needed = total_water_l / req.tank_capacity_l
            per_tank_qty = round(total_qty / tanks_needed, 2) if tanks_needed > 0 else total_qty
            formula_str = (
                f"{dosage_val} {dosage_unit} × {req.treated_area_ha} ha = {total_qty} {out_unit} total "
                f"(in {total_water_l} L total water ≈ {per_tank_qty} {out_unit} per {req.tank_capacity_l} L tank)"
            )
        else:
            per_tank_qty = total_qty
            formula_str = (
                f"{dosage_val} {dosage_unit} × {req.treated_area_ha} ha = {total_qty} {out_unit} "
                f"in {total_water_l} L recommended water"
            )
    else:
        return DosageCalculationResult(
            allowed=False,
            error_code="INCOMPATIBLE_UNIT",
            message_en="Unsupported dosage unit.",
            message_kn="ಬೆಂಬಲಿತವಲ್ಲದ ಪ್ರಮಾಣ ಘಟಕ.",
        )

    # Smart Measure Assistant — ONLY enabled if calibrated_cap_ml is explicitly recorded & unit is ml
    cap_ml: Optional[float] = product["calibrated_cap_ml"]
    if out_unit == "ml" and cap_ml is not None and cap_ml > 0:
        caps_needed = round(per_tank_qty / cap_ml, 2)
        smart_measure = {
            "calibrated_cap_available": True,
            "calibrated_cap_ml": cap_ml,
            "caps_per_tank": caps_needed,
            "recommendation_en": f"Calibrated bottle cap ({cap_ml} ml): measure {caps_needed} cap(s) per tank.",
            "recommendation_kn": f"ಅಳತೆ ಮಾಡಿದ ಬಾಟಲಿ ಮುಚ್ಚಳ ({cap_ml} ml): ಪ್ರತಿ ಟ್ಯಾಂಕ್‌ಗೆ {caps_needed} ಮುಚ್ಚಳ ಹಾಕಿ.",
        }
    else:
        smart_measure = {
            "calibrated_cap_available": False,
            "calibrated_cap_ml": None,
            "caps_per_tank": None,
            "recommendation_en": "No verified calibrated cap recorded for this package. Use a graduated measuring cylinder or spoon (never guess from bottle cap size).",
            "recommendation_kn": "ಈ ಪ್ಯಾಕ್‌ಗೆ ದೃಢೀಕರಿಸಿದ ಮುಚ್ಚಳದ ಅಳತೆ ದಾಖಲಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಅಳತೆ ಕಪ್ ಅಥವಾ ಚಮಚವನ್ನು ಬಳಸಿ.",
        }

    return DosageCalculationResult(
        allowed=True,
        message_en=f"Verified mix: {per_tank_qty} {out_unit} per tank.",
        message_kn=f"ಪರಿಶೀಲಿತ ಅಳತೆ: ಪ್ರತಿ ಟ್ಯಾಂಕ್‌ಗೆ {per_tank_qty} {out_unit}.",
        verified_dosage_value=dosage_val,
        verified_dosage_unit=dosage_unit,
        tank_capacity_l=req.tank_capacity_l,
        treated_area_ha=req.treated_area_ha,
        calculation_formula=formula_str,
        final_quantity=per_tank_qty,
        final_unit=out_unit,
        total_all_tanks_quantity=total_qty,
        source_reference=source_ref,
        smart_measure=smart_measure,
    )
