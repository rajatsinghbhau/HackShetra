"""Deterministic pesticide verification engine.

Core rule:
NO VERIFIED EVIDENCE = NO GREEN APPROVAL.
Never uses an LLM confidence score as an approval mechanism.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timezone
from typing import Optional

from .config import get_settings
from .models import (
    SourceReference,
    VerificationDecision,
    VerificationResult,
    VerifyUseRequest,
)


def _norm(val: Optional[str]) -> str:
    return (val or "").strip().lower()


def _parse_date(date_str: Optional[str]) -> Optional[date]:
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(date_str[:10])
        except ValueError:
            return None


def _is_stale(verified_at: Optional[str], max_age_days: int, today: Optional[date] = None) -> bool:
    parsed = _parse_date(verified_at)
    if parsed is None:
        return True
    ref_today = today or datetime.now(timezone.utc).date()
    return (ref_today - parsed).days > max_age_days


def _row_to_source(row: sqlite3.Row | None) -> Optional[SourceReference]:
    if row is None:
        return None
    return SourceReference(
        source_id=row["id"],
        publisher=row["publisher"],
        document_title=row["document_title"],
        document_url=row["document_url"],
        publication_date=row["publication_date"],
        checked_at=row["checked_at"],
        document_version=row["document_version"],
    )


def _row_to_product_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "product_name": row["product_name"],
        "brand_names": json.loads(row["brand_names_json"]),
        "formulation": row["formulation"],
        "active_ingredients": json.loads(row["active_ingredients_json"]),
        "concentration": row["concentration"],
        "manufacturer": row["manufacturer"],
        "registration_information": row["registration_information"],
        "calibrated_cap_ml": row["calibrated_cap_ml"],
        "source_id": row["source_id"],
        "verified_at": row["verified_at"],
        "record_status": row["record_status"],
        "is_demo": bool(row["is_demo"]),
    }


def _row_to_use_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "product_id": row["product_id"],
        "crop": row["crop"],
        "crop_kn": row["crop_kn"],
        "pest": row["pest"],
        "pest_kn": row["pest_kn"],
        "dosage_value": row["dosage_value"],
        "dosage_unit": row["dosage_unit"],
        "water_volume_l_per_ha": row["water_volume_l_per_ha"],
        "treated_area_required": bool(row["treated_area_required"]),
        "application_conditions": row["application_conditions"],
        "application_conditions_kn": row["application_conditions_kn"],
        "phi_days": row["phi_days"],
        "is_prohibited": bool(row["is_prohibited"]),
        "prohibition_reason": row["prohibition_reason"],
        "prohibition_reason_kn": row["prohibition_reason_kn"],
        "source_id": row["source_id"],
        "verification_status": row["verification_status"],
        "verified_at": row["verified_at"],
    }


def find_product_candidates(conn: sqlite3.Connection, query_name: str) -> list[sqlite3.Row]:
    q = _norm(query_name)
    if not q:
        return []
    strict = get_settings().production_strict_mode
    rows = conn.execute(
        "SELECT * FROM products WHERE is_demo = 0" if strict else "SELECT * FROM products"
    ).fetchall()
    exact: list[sqlite3.Row] = []
    partial: list[sqlite3.Row] = []
    for row in rows:
        pname = _norm(row["product_name"])
        brands = [_norm(b) for b in json.loads(row["brand_names_json"])]
        active = [_norm(a) for a in json.loads(row["active_ingredients_json"])]
        if q == pname or q in brands:
            exact.append(row)
        elif q in pname or any(q in b or b in q for b in brands) or any(q in a for a in active):
            partial.append(row)
    return exact if exact else partial


def verify_pesticide_use(
    conn: sqlite3.Connection,
    req: VerifyUseRequest,
    today: Optional[date] = None,
    max_db_age_days: Optional[int] = None,
) -> VerificationResult:
    """Evaluate exact product, formulation, crop, pest, and freshness rules deterministically."""
    settings = get_settings()
    age_limit = max_db_age_days if max_db_age_days is not None else settings.krishikavach_max_db_age_days

    # 1. Farmer must confirm exact product & formulation first.
    if not req.farmer_confirmed_product:
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Product Confirmation Required",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಉತ್ಪನ್ನ ದೃಢೀಕರಣ ಅಗತ್ಯವಿದೆ",
            reason_en="Product identity and formulation have not been confirmed by the farmer.",
            reason_kn="ರೈತರು ಔಷಧಿಯ ಹೆಸರು ಮತ್ತು ರೂಪವನ್ನು (Formulation) ಇನ್ನೂ ದೃಢೀಕರಿಸಿಲ್ಲ.",
            explanation_en="Please confirm the exact product name and formulation from the bottle before checking crop approval.",
            explanation_kn="ಬೆಳೆ ಅನುಮತಿ ಪರಿಶೀಲಿಸುವ ಮೊದಲು ಬಾಟಲಿಯ ಮೇಲಿರುವ ನಿಖರ ಹೆಸರು ಮತ್ತು ಪ್ರಮಾಣವನ್ನು ದೃಢೀಕರಿಸಿ.",
            missing_information=["farmer_product_confirmation"],
        )

    # 2. Offline cache freshness check: never show GREEN if cache freshness is unknown or stale (> 30 days).
    if req.is_offline_cache:
        if not req.cache_synced_at or _is_stale(req.cache_synced_at, 30, today=today):
            return VerificationResult(
                decision=VerificationDecision.YELLOW,
                decision_label_en="CANNOT VERIFY — Offline Cache Stale or Unsynced",
                decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಆಫ್‌ಲೈನ್ ಮಾಹಿತಿ ಹಳೆಯದಾಗಿದೆ",
                reason_en="Cannot confirm that offline cached pesticide records are current.",
                reason_kn="ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿರುವ ಔಷಧಿ ಮಾಹಿತಿ ಇತ್ತೀಚಿನದಾಗಿದೆ ಎಂದು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.",
                explanation_en="Connect to the internet to sync verified records before relying on approval.",
                explanation_kn="ಅನುಮೋದನೆಗಾಗಿ ದಯವಿಟ್ಟು ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕಿಸಿ ಇತ್ತೀಚಿನ ಮಾಹಿತಿಯನ್ನು ಸಿಂಕ್ ಮಾಡಿ.",
                database_verification_date=req.cache_synced_at,
                missing_information=["fresh_offline_sync"],
            )

    # 3. Locate product in verified database.
    product_row: sqlite3.Row | None = None
    if req.product_id:
        candidate_row = conn.execute(
            "SELECT * FROM products WHERE id = ?", (req.product_id,)
        ).fetchone()
        if candidate_row is not None and (not settings.production_strict_mode or not bool(candidate_row["is_demo"])):
            product_row = candidate_row

    if product_row is None:
        candidates = find_product_candidates(conn, req.product_name)
        if len(candidates) > 1:
            # Ambiguous product name without exact formulation match check
            exact_form = [c for c in candidates if _norm(c["formulation"]) == _norm(req.formulation)]
            non_demo_exact = [c for c in exact_form if not bool(c["is_demo"])]
            if len(non_demo_exact) == 1:
                product_row = non_demo_exact[0]
            elif len(exact_form) == 1:
                product_row = exact_form[0]
            else:
                return VerificationResult(
                    decision=VerificationDecision.YELLOW,
                    decision_label_en="CANNOT VERIFY — Ambiguous Product Identity",
                    decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಉತ್ಪನ್ನದ ಗುರುತು ಅಸ್ಪಷ್ಟವಾಗಿದೆ",
                    reason_en="Multiple candidate products matched; exact product identity could not be resolved.",
                    reason_kn="ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ಉತ್ಪನ್ನಗಳು ಹೋಲಿಕೆಯಾಗಿವೆ; ನಿಖರ ಉತ್ಪನ್ನವನ್ನು ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
                    explanation_en="Select the exact product and formulation from the verified library.",
                    explanation_kn="ಪರಿಶೀಲಿತ ಪಟ್ಟಿಯಿಂದ ನಿಖರವಾದ ಉತ್ಪನ್ನ ಮತ್ತು ರೂಪವನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
                    missing_information=["exact_product_identity"],
                )
        elif len(candidates) == 1:
            product_row = candidates[0]

    if product_row is None:
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Product Not in Verified Database",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಪರಿಶೀಲಿತ ಪಟ್ಟಿಯಲ್ಲಿ ಈ ಔಷಧಿ ಇಲ್ಲ",
            reason_en=f"No verified record found for '{req.product_name}'. Note: missing record does not mean legally prohibited.",
            reason_kn=f"'{req.product_name}' ಔಷಧಿಗೆ ಪರಿಶೀಲಿತ ದಾಖಲೆ ಲಭ್ಯವಿಲ್ಲ. ಇದು ನಿಷೇಧಿತ ಎಂದು ಅರ್ಥವಲ್ಲ, ಆದರೆ ದೃಢೀಕರಣ ಲಭ್ಯವಿಲ್ಲ.",
            explanation_en="We cannot verify this product because it is absent from our verified database. Please consult an agricultural officer or check the CIB&RC label.",
            explanation_kn="ಈ ಔಷಧಿಯ ಪರಿಶೀಲಿತ ಮಾಹಿತಿ ನಮ್ಮಲ್ಲಿ ಇಲ್ಲ. ದಯವಿಟ್ಟು ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ ಅಥವಾ ಬಾಟಲಿ ಚೀಟಿಯನ್ನು ನೋಡಿ.",
            missing_information=["verified_product_record"],
        )

    source_row = conn.execute(
        "SELECT * FROM sources WHERE id = ?", (product_row["source_id"],)
    ).fetchone()
    product_dict = _row_to_product_dict(product_row)
    source_ref = _row_to_source(source_row)

    # 4. Exact formulation check.
    if _norm(product_row["formulation"]) != _norm(req.formulation):
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Formulation Mismatch",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಔಷಧಿ ರೂಪ (Formulation) ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ",
            reason_en=f"Entered formulation '{req.formulation}' does not match verified record '{product_row['formulation']}'.",
            reason_kn=f"ನೀವು ನಮೂದಿಸಿದ '{req.formulation}' ಪ್ರಮಾಣವು ಪರಿಶೀಲಿತ ದಾಖಲೆಯ '{product_row['formulation']}' ಜೊತೆ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.",
            explanation_en="Different formulations have different concentrations and crop approvals. Do not spray until the exact formulation matches.",
            explanation_kn="ಬೇರೆ ಬೇರೆ ಪ್ರಮಾಣದ ಔಷಧಿಗಳಿಗೆ ಬೇರೆ ಬೇರೆ ನಿಯಮಗಳಿರುತ್ತವೆ. ನಿಖರ ಪ್ರಮಾಣ ಹೊಂದಿಕೆಯಾಗುವವರೆಗೆ ಸಿಂಪಡಿಸಬೇಡಿ.",
            matched_product=product_dict,
            supporting_source=source_ref,
            source_date=source_row["publication_date"] if source_row else None,
            database_verification_date=product_row["verified_at"],
            missing_information=["matching_formulation"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    # 5. Concentration & active ingredient checks if provided.
    if req.concentration and _norm(req.concentration) not in _norm(product_row["concentration"]) and _norm(product_row["concentration"]) not in _norm(req.concentration):
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Concentration Mismatch",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಶಕ್ತಿ ಪ್ರಮಾಣ (Concentration) ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ",
            reason_en=f"Entered concentration '{req.concentration}' does not match '{product_row['concentration']}'.",
            reason_kn=f"ನಮೂದಿಸಿದ ಶಕ್ತಿ ಪ್ರಮಾಣ '{req.concentration}' ಪರಿಶೀಲಿತ ದಾಖಲೆ '{product_row['concentration']}' ಜೊತೆ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.",
            explanation_en="Verify the active ingredient concentration printed on the bottle label.",
            explanation_kn="ಬಾಟಲಿಯ ಮೇಲಿರುವ ಸಕ್ರಿಯ ಘಟಕದ ಪ್ರಮಾಣವನ್ನು ಮರುಪರಿಶೀಲಿಸಿ.",
            matched_product=product_dict,
            supporting_source=source_ref,
            source_date=source_row["publication_date"] if source_row else None,
            database_verification_date=product_row["verified_at"],
            missing_information=["matching_concentration"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    if req.active_ingredient:
        actives = [_norm(a) for a in json.loads(product_row["active_ingredients_json"])]
        if _norm(req.active_ingredient) not in actives:
            return VerificationResult(
                decision=VerificationDecision.YELLOW,
                decision_label_en="CANNOT VERIFY — Active Ingredient Mismatch",
                decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಸಕ್ರಿಯ ಘಟಕ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ",
                reason_en=f"Active ingredient '{req.active_ingredient}' does not match verified record.",
                reason_kn=f"ಸಕ್ರಿಯ ಘಟಕ '{req.active_ingredient}' ಪರಿಶೀಲಿತ ದಾಖಲೆಯೊಂದಿಗೆ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.",
                explanation_en="Check the active ingredient on the bottle before proceeding.",
                explanation_kn="ಬಾಟಲಿಯ ಮೇಲಿರುವ ರಾಸಾಯನಿಕ ಘಟಕವನ್ನು ಪರಿಶೀಲಿಸಿ.",
                matched_product=product_dict,
                supporting_source=source_ref,
                source_date=source_row["publication_date"] if source_row else None,
                database_verification_date=product_row["verified_at"],
                missing_information=["matching_active_ingredient"],
                is_demo_data=bool(product_row["is_demo"]),
            )

    # 6. Product record status & freshness check.
    if product_row["record_status"] != "VERIFIED" or _is_stale(product_row["verified_at"], age_limit, today=today):
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Database Record Outdated or Unverified",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ದಾಖಲೆ ಹಳೆಯದಾಗಿದೆ ಅಥವಾ ಪರಿಶೀಲನೆ ಬಾಕಿ ಇದೆ",
            reason_en=f"Product record status is '{product_row['record_status']}' (last verified {product_row['verified_at']}).",
            reason_kn=f"ಉತ್ಪನ್ನದ ಸ್ಥಿತಿ '{product_row['record_status']}' (ಕೊನೆಯ ಪರಿಶೀಲನೆ: {product_row['verified_at']}).",
            explanation_en="Approval cannot be granted from outdated or unverified database records.",
            explanation_kn="ಹಳೆಯ ಅಥವಾ ಅಪೂರ್ಣ ದಾಖಲೆಗಳ ಆಧಾರದ ಮೇಲೆ ಹಸಿರು ಅನುಮೋದನೆ ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ.",
            matched_product=product_dict,
            supporting_source=source_ref,
            source_date=source_row["publication_date"] if source_row else None,
            database_verification_date=product_row["verified_at"],
            missing_information=["current_product_verification"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    # 7. Crop and pest check.
    crop_q = _norm(req.crop)
    pest_q = _norm(req.pest)
    if not crop_q or not pest_q:
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Crop or Pest Missing",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಬೆಳೆ ಅಥವಾ ಕೀಟದ ಮಾಹಿತಿ ಇಲ್ಲ",
            reason_en="Both crop and target pest must be specified.",
            reason_kn="ಬೆಳೆ ಮತ್ತು ಕೀಟ ಎರಡನ್ನೂ ಆಯ್ಕೆ ಮಾಡುವುದು ಅಗತ್ಯ.",
            explanation_en="Select both your crop and target pest to run verification.",
            explanation_kn="ಪರಿಶೀಲನೆಗಾಗಿ ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ಕೀಟವನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
            matched_product=product_dict,
            missing_information=["crop_and_pest_selection"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    use_rows = conn.execute(
        "SELECT * FROM approved_uses WHERE product_id = ?", (product_row["id"],)
    ).fetchall()

    # Exact crop + pest matches
    exact_matches = [
        u for u in use_rows
        if _norm(u["crop"]) == crop_q and _norm(u["pest"]) == pest_q
    ]
    # Also check crop-level prohibitions or product-wide discontinuation (crop == "*")
    crop_prohibitions = [
        u for u in use_rows
        if (_norm(u["crop"]) == crop_q or _norm(u["crop"]) == "*") and bool(u["is_prohibited"])
    ]

    # Contradictory source check
    if len(exact_matches) > 1:
        statuses = {(bool(u["is_prohibited"]), u["dosage_value"], u["dosage_unit"], u["phi_days"]) for u in exact_matches}
        if len(statuses) > 1:
            return VerificationResult(
                decision=VerificationDecision.YELLOW,
                decision_label_en="CANNOT VERIFY — Contradictory Reference Records",
                decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಪರಸ್ಪರ ವಿರೋಧಿ ದಾಖಲೆಗಳು ಕಂಡುಬಂದಿವೆ",
                reason_en="Multiple conflicting records exist for this product, crop, and pest combination.",
                reason_kn="ಈ ಬೆಳೆ ಮತ್ತು ಕೀಟಕ್ಕೆ ಸಂಬಂಧಿಸಿದಂತೆ ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ವಿಭಿನ್ನ ದಾಖಲೆಗಳಿವೆ.",
                explanation_en="An administrator must reconcile conflicting source records before approval.",
                explanation_kn="ತಜ್ಞರು ದಾಖಲೆಗಳನ್ನು ಸರಿಪಡಿಸುವವರೆಗೆ ಈ ಬಳಕೆಗೆ ಅನುಮೋದನೆ ನೀಡಲಾಗುವುದಿಲ್ಲ.",
                matched_product=product_dict,
                supporting_source=source_ref,
                source_date=source_row["publication_date"] if source_row else None,
                database_verification_date=product_row["verified_at"],
                missing_information=["reconciled_source_record"],
                is_demo_data=bool(product_row["is_demo"]),
            )

    selected_use: sqlite3.Row | None = exact_matches[0] if exact_matches else None

    # Check if there is a verified prohibition on this crop+pest or crop-wide prohibition
    if selected_use is None and crop_prohibitions:
        # Only treat as confirmed prohibition if there's an explicit crop-level prohibition
        prohibited_use = crop_prohibitions[0]
        use_source = conn.execute(
            "SELECT * FROM sources WHERE id = ?", (prohibited_use["source_id"],)
        ).fetchone()
        return VerificationResult(
            decision=VerificationDecision.RED,
            decision_label_en="NOT SUPPORTED / PROHIBITED",
            decision_label_kn="ಬಳಕೆಗೆ ಅನುಮತಿ ಇಲ್ಲ / ನಿಷೇಧಿತ",
            reason_en=prohibited_use["prohibition_reason"] or f"{product_row['product_name']} is prohibited on {req.crop}.",
            reason_kn=prohibited_use["prohibition_reason_kn"] or f"{req.crop} ಬೆಳೆಗೆ {product_row['product_name']} ಬಳಸಲು ಅನುಮತಿ ಇಲ್ಲ.",
            explanation_en="Authoritative restriction records prohibit this product on the selected crop.",
            explanation_kn="ಅಧಿಕೃತ ನಿಯಮಗಳ ಪ್ರಕಾರ ಈ ಬೆಳೆಗೆ ಈ ಔಷಧಿಯನ್ನು ಬಳಸುವಂತಿಲ್ಲ.",
            is_confirmed_prohibition=True,
            matched_product=product_dict,
            matched_approved_use=_row_to_use_dict(prohibited_use),
            supporting_source=_row_to_source(use_source) or source_ref,
            source_date=use_source["publication_date"] if use_source else None,
            database_verification_date=prohibited_use["verified_at"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    if selected_use is None:
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Crop/Pest Combination Not Found",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಬೆಳೆ/ಕೀಟದ ದಾಖಲೆ ಲಭ್ಯವಿಲ್ಲ",
            reason_en=(
                f"No verified approved-use record exists for {product_row['product_name']} on {req.crop} ({req.pest}). "
                "This is a lack of verified support, not necessarily a confirmed legal prohibition."
            ),
            reason_kn=(
                f"{req.crop} ({req.pest}) ಬೆಳೆಗೆ {product_row['product_name']} ಬಳಕೆಯ ಪರಿಶೀಲಿತ ದಾಖಲೆ ಇಲ್ಲ. "
                "ಇದು ಕಾನೂನು ನಿಷೇಧವಲ್ಲ, ಆದರೆ ದೃಢೀಕರಿಸಿದ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ."
            ),
            explanation_en="Do not spray without checking the physical bottle leaflet or consulting a local Krishi Vigyan Kendra.",
            explanation_kn="ಬಾಟಲಿಯ ಮೇಲಿನ ಸೂಚನೆ ಅಥವಾ ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರವನ್ನು ಕೇಳದೆ ಸಿಂಪಡಿಸಬೇಡಿ.",
            matched_product=product_dict,
            supporting_source=source_ref,
            source_date=source_row["publication_date"] if source_row else None,
            database_verification_date=product_row["verified_at"],
            missing_information=[f"approved_use:{req.crop}:{req.pest}"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    use_source_row = conn.execute(
        "SELECT * FROM sources WHERE id = ?", (selected_use["source_id"],)
    ).fetchone()
    use_source_ref = _row_to_source(use_source_row) or source_ref
    use_dict = _row_to_use_dict(selected_use)

    # 8. Confirmed prohibition check.
    if bool(selected_use["is_prohibited"]):
        return VerificationResult(
            decision=VerificationDecision.RED,
            decision_label_en="NOT SUPPORTED / PROHIBITED",
            decision_label_kn="ಬಳಕೆಗೆ ಅನುಮತಿ ಇಲ್ಲ / ನಿಷೇಧಿತ",
            reason_en=selected_use["prohibition_reason"] or "Selected crop/pest use is prohibited or not supported.",
            reason_kn=selected_use["prohibition_reason_kn"] or "ಈ ಬೆಳೆ ಮತ್ತು ಕೀಟಕ್ಕೆ ಈ ಔಷಧಿ ಬಳಸಲು ಅನುಮತಿ ಇಲ್ಲ.",
            explanation_en="Do NOT spray this pesticide for the selected crop and pest.",
            explanation_kn="ದಯವಿಟ್ಟು ಈ ಬೆಳೆಗೆ ಈ ಔಷಧಿಯನ್ನು ಸಿಂಪಡಿಸಬೇಡಿ.",
            is_confirmed_prohibition=True,
            matched_product=product_dict,
            matched_approved_use=use_dict,
            supporting_source=use_source_ref,
            source_date=use_source_row["publication_date"] if use_source_row else None,
            database_verification_date=selected_use["verified_at"],
            is_demo_data=bool(product_row["is_demo"]),
        )

    # 9. Check completeness and freshness of the approved-use record.
    missing: list[str] = []
    if selected_use["verification_status"] != "VERIFIED":
        missing.append("approved_use_verification_status")
    if _is_stale(selected_use["verified_at"], age_limit, today=today):
        missing.append("fresh_approved_use_verification")
    if selected_use["dosage_value"] is None or not selected_use["dosage_unit"]:
        missing.append("verified_dosage")
    if selected_use["phi_days"] is None:
        missing.append("pre_harvest_interval (PHI)")

    if missing:
        return VerificationResult(
            decision=VerificationDecision.YELLOW,
            decision_label_en="CANNOT VERIFY — Incomplete Verification Data",
            decision_label_kn="ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ — ಅಪೂರ್ಣ ಸುರಕ್ಷತಾ ಮಾಹಿತಿ",
            reason_en=f"Verified record is missing required safety fields: {', '.join(missing)}.",
            reason_kn=f"ಸುರಕ್ಷತಾ ದೃಢೀಕರಣಕ್ಕೆ ಅಗತ್ಯವಿರುವ ಮಾಹಿತಿ ಅಪೂರ್ಣವಾಗಿದೆ ({', '.join(missing)}).",
            explanation_en=(
                "KrishiKavach withholds Green approval whenever dosage, freshness, or Pre-Harvest Interval (PHI) is unverified. "
                "Check the physical bottle label or ask an agricultural officer."
            ),
            explanation_kn="ಪ್ರಮಾಣ ಅಥವಾ ಕೊಯ್ಲು ಕಾಯುವ ದಿನಗಳ (PHI) ಮಾಹಿತಿ ಪೂರ್ಣವಾಗಿಲ್ಲದ ಕಾರಣ ಹಸಿರು ಅನುಮೋದನೆ ನೀಡಲಾಗುವುದಿಲ್ಲ.",
            matched_product=product_dict,
            matched_approved_use=use_dict,
            supporting_source=use_source_ref,
            source_date=use_source_row["publication_date"] if use_source_row else None,
            database_verification_date=selected_use["verified_at"],
            missing_information=missing,
            is_demo_data=bool(product_row["is_demo"]),
        )

    # 10. All deterministic checks passed -> GREEN!
    return VerificationResult(
        decision=VerificationDecision.GREEN,
        decision_label_en="VERIFIED SUPPORT",
        decision_label_kn="ಪರಿಶೀಲಿತ ಅನುಮೋದನೆ (ಸುರಕ್ಷಿತ ಬಳಕೆ)",
        reason_en=(
            f"Verified records support {product_row['product_name']} for {selected_use['crop']} "
            f"against {selected_use['pest']} at {selected_use['dosage_value']} {selected_use['dosage_unit']} "
            f"(PHI: {selected_use['phi_days']} days)."
        ),
        reason_kn=(
            f"{selected_use['crop_kn']} ಬೆಳೆಯ {selected_use['pest_kn']} ನಿಯಂತ್ರಣಕ್ಕೆ "
            f"{product_row['product_name']} ({selected_use['dosage_value']} {selected_use['dosage_unit']}) ಬಳಸಲು "
            f"ಪರಿಶೀಲಿತ ದಾಖಲೆಗಳಲ್ಲಿ ಅನುಮೋದನೆ ಇದೆ (ಕೊಯ್ಲು ಕಾಯುವ ಅವಧಿ: {selected_use['phi_days']} ದಿನಗಳು)."
        ),
        explanation_en=selected_use["application_conditions"],
        explanation_kn=selected_use["application_conditions_kn"],
        is_confirmed_prohibition=False,
        matched_product=product_dict,
        matched_approved_use=use_dict,
        supporting_source=use_source_ref,
        source_date=use_source_row["publication_date"] if use_source_row else None,
        database_verification_date=selected_use["verified_at"],
        missing_information=[],
        is_demo_data=bool(product_row["is_demo"]),
    )


def check_duplicate_active_ingredient(
    conn: sqlite3.Connection,
    active_ingredients: list[str],
    crop: str,
    today: Optional[date] = None,
) -> Optional[dict]:
    """Warn if the same active ingredient was recently sprayed on this crop (even under a different brand)."""
    if not active_ingredients or not crop.strip():
        return None

    ref_today = today or datetime.now(timezone.utc).date()
    norm_actives = {_norm(a) for a in active_ingredients if a.strip()}
    rows = conn.execute(
        "SELECT id, product_name, active_ingredient, crop, application_date, earliest_harvest_date, is_demo FROM spray_records WHERE lower(crop) = lower(?) ORDER BY application_date DESC",
        (crop.strip(),),
    ).fetchall()

    for r in rows:
        if _norm(r["active_ingredient"]) in norm_actives:
            app_d = _parse_date(r["application_date"])
            if app_d is None:
                continue
            days_ago = (ref_today - app_d).days
            if 0 <= days_ago <= 14:
                return {
                    "triggered": True,
                    "active_ingredient": r["active_ingredient"],
                    "previous_product": r["product_name"],
                    "previous_date": r["application_date"],
                    "days_ago": days_ago,
                    "is_demo_record": bool(r["is_demo"]),
                    "warning_en": (
                        f"Resistance & Overlap Guard: '{r['active_ingredient']}' was already sprayed on {crop} "
                        f"{days_ago} day(s) ago ({r['application_date']} via {r['product_name']}). "
                        "Repeating the same chemical group builds pest resistance and risks exceeding residue limits."
                    ),
                    "warning_kn": (
                        f"ಎಚ್ಚರಿಕೆ: '{r['active_ingredient']}' ರಾಸಾಯನಿಕವನ್ನು {crop} ಬೆಳೆಗೆ "
                        f"{days_ago} ದಿನಗಳ ಹಿಂದೆಯೇ ({r['application_date']}) ಸಿಂಪಡಿಸಲಾಗಿದೆ. "
                        "ಅದೇ ಗುಂಪಿನ ಔಷಧಿಯನ್ನು ಮತ್ತೆ ಬಳಸಿದರೆ ಕೀಟ ನಿರೋಧಕ ಶಕ್ತಿ ಹೆಚ್ಚಾಗಬಹುದು."
                    ),
                }
    return None
