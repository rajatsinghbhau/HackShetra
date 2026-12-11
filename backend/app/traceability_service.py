"""3-Layer QR & Batch Traceability service for KrishiKavach 2.0.

Honest scope & regulatory grounding:
- Ministry of Agriculture & Farmers Welfare (Lok Sabha reply, 11 Feb 2025):
  2,222 spurious samples out of 80,789 analysed in 2023-24 (2.75%).
- MoA&FW / GS1 India 3 June 2025 QR traceability notification (GTIN/UID, batch,
  manufacturing date, expiry date, URL).
- No nationwide public API exists today to authenticate every Indian agricultural
  pesticide bottle. Therefore:
  1. Never claim universal counterfeit detection.
  2. Never mark a bottle 'FAKE' merely because a QR code is absent/unreadable.
  3. Even a MATCH against a participating [DEMO] manufacturer record does NOT
     prove physical liquid purity (copied QR codes require duplicate-scan telemetry).
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from typing import Optional
from urllib.parse import parse_qs, urlparse


# Clearly labelled [DEMO] participating manufacturer traceability test registry
DEMO_MANUFACTURER_REGISTRY: dict[str, dict] = {
    "KK-COR-2026-8841": {
        "uid": "KK-COR-2026-8841",
        "gtin": "08901234560012",
        "manufacturer": "Demo Agro Sciences Pvt Ltd",
        "product_name": "Chlorantraniliprole 18.5% SC",
        "brand_name": "Coragen",
        "batch_number": "DEMO-B2026-11",
        "manufacturing_date": "2026-07",
        "expiry_date": "2028-07",
        "is_demo": True,
        "status": "ACTIVE_TEST_RECORD",
    },
    "KK-IMIDA-2026-3310": {
        "uid": "KK-IMIDA-2026-3310",
        "gtin": "08901234560029",
        "manufacturer": "Demo CropCare India",
        "product_name": "Imidacloprid 17.8% SL",
        "brand_name": "Confidor",
        "batch_number": "DEMO-IM-04",
        "manufacturing_date": "2026-08",
        "expiry_date": "2028-07",
        "is_demo": True,
        "status": "ACTIVE_TEST_RECORD",
    },
}

REGULATORY_CONTEXT = {
    "terminology": {
        "counterfeit": "A product falsely presented as a genuine brand or registered product.",
        "substandard": "A product that fails prescribed chemical/quality specifications.",
        "spurious": "A legal/regulatory category under the Insecticides Act covering fraudulent or misbranded products.",
    },
    "spurious_stats_india": "2,222 spurious samples out of 80,789 analysed (2.75%) in 2023-24 (Lok Sabha reply, 11 Feb 2025).",
    "qr_mandate": "MoA&FW / GS1 India 3 June 2025 QR traceability direction (GTIN/UID, batch, mfg date, expiry, link).",
    "public_api_gap": "No open nationwide government authentication API exists for all agrochemical bottles; live verification requires manufacturer integration.",
}


def parse_qr_payload(raw_qr: Optional[str]) -> dict:
    """Parse GS1 Digital Link, JSON, or key-value QR text without fabricating missing values."""
    text = (raw_qr or "").strip()
    if not text:
        return {"present": False, "format": None, "uid": None, "gtin": None, "batch": None, "expiry": None, "url": None}

    result: dict[str, Optional[str] | bool] = {
        "present": True,
        "format": "TEXT",
        "uid": None,
        "gtin": None,
        "batch": None,
        "expiry": None,
        "url": None,
    }

    # Try JSON QR
    if text.startswith("{"):
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                result["format"] = "JSON"
                result["uid"] = obj.get("uid") or obj.get("serial") or obj.get("id")
                result["gtin"] = obj.get("gtin")
                result["batch"] = obj.get("batch") or obj.get("batch_number")
                result["expiry"] = obj.get("exp") or obj.get("expiry_date")
                result["url"] = obj.get("url")
                return result
        except json.JSONDecodeError:
            pass

    # Try URL / GS1 Digital Link (e.g. https://demo-mfg.krishikavach.in/01/08901234560012/10/DEMO-B2026-11/21/KK-COR-2026-8841?exp=2028-07)
    if text.lower().startswith("http://") or text.lower().startswith("https://"):
        parsed = urlparse(text)
        result["format"] = "GS1_URL"
        result["url"] = text
        segs = [s for s in parsed.path.split("/") if s]
        for i in range(len(segs) - 1):
            ai, val = segs[i], segs[i + 1]
            if ai == "01":
                result["gtin"] = val
            elif ai == "10":
                result["batch"] = val
            elif ai == "21":
                result["uid"] = val
        qs = parse_qs(parsed.query)
        result["uid"] = result["uid"] or (qs.get("uid") or qs.get("serial") or [None])[0]
        result["batch"] = result["batch"] or (qs.get("batch") or qs.get("lot") or [None])[0]
        result["expiry"] = (qs.get("exp") or qs.get("expiry") or [None])[0]
        result["gtin"] = result["gtin"] or (qs.get("gtin") or [None])[0]
        return result

    # Key-value or raw UID string
    kv_uid = re.search(r"(?:uid|serial|id)\s*[:=]\s*([A-Za-z0-9._-]+)", text, re.I)
    kv_batch = re.search(r"(?:batch|lot)\s*[:=]\s*([A-Za-z0-9._-]+)", text, re.I)
    kv_exp = re.search(r"(?:exp|expiry)\s*[:=]\s*([0-9-]+)", text, re.I)
    if kv_uid or kv_batch or kv_exp:
        result["format"] = "KEY_VALUE"
        result["uid"] = kv_uid.group(1) if kv_uid else None
        result["batch"] = kv_batch.group(1) if kv_batch else None
        result["expiry"] = kv_exp.group(1) if kv_exp else None
    else:
        result["uid"] = text.split()[0]
    return result


def _parse_year_month(exp_str: Optional[str]) -> Optional[date]:
    if not exp_str:
        return None
    clean = exp_str.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m", "%d-%m-%Y", "%m/%Y"):
        try:
            dt = datetime.strptime(clean[:10], fmt)
            if fmt in ("%Y-%m", "%m/%Y"):
                # end of expiry month approximation (28th safe check or 1st of next)
                return date(dt.year, dt.month, 28)
            return dt.date()
        except ValueError:
            continue
    return None


def _dates_match(a: Optional[str], b: Optional[str]) -> bool:
    if not a or not b:
        return True
    sa, sb = a.strip().lower(), b.strip().lower()
    if sa == sb:
        return True
    da, db = _parse_year_month(sa), _parse_year_month(sb)
    if da and db:
        return da.year == db.year and da.month == db.month
    return False


def verify_bottle_traceability(
    product_name: Optional[str],
    manufacturer: Optional[str],
    registration_information: Optional[str],
    batch_number: Optional[str],
    manufacturing_date: Optional[str],
    expiry_date: Optional[str],
    qr_payload: Optional[str] = None,
    today: Optional[date] = None,
) -> dict:
    """Run honest 3-layer traceability check returning MATCH, MISMATCH, or UNVERIFIED."""
    ref_today = today or datetime.now(timezone.utc).date()

    # Layer 1: Visual & Label Integrity
    missing_label_fields = []
    if not product_name or not product_name.strip():
        missing_label_fields.append("product_name")
    if not registration_information or not registration_information.strip():
        missing_label_fields.append("registration_information")
    if not batch_number or not batch_number.strip():
        missing_label_fields.append("batch_number")
    if not expiry_date or not expiry_date.strip():
        missing_label_fields.append("expiry_date")

    parsed_exp = _parse_year_month(expiry_date)
    is_expired = bool(parsed_exp and parsed_exp < ref_today)

    layer1 = {
        "name": "Layer 1 — Visual & Label Check",
        "status": "CONFLICT" if is_expired else ("INCOMPLETE" if missing_label_fields else "COMPLETE"),
        "missing_fields": missing_label_fields,
        "is_expired": is_expired,
        "details_en": (
            f"Bottle label appears EXPIRED (Expiry: {expiry_date}). Do not use expired formulations."
            if is_expired
            else (
                f"Missing mandatory traceability label fields: {', '.join(missing_label_fields)}."
                if missing_label_fields
                else "Registration, batch number, and expiry date are present on the bottle label."
            )
        ),
        "details_kn": (
            f"ಬಾಟಲಿಯ ಅವಧಿ ಮುಗಿದಿದೆ ({expiry_date}). ಅವಧಿ ಮೀರಿದ ಔಷಧಿಯನ್ನು ಬಳಸಬೇಡಿ."
            if is_expired
            else (
                f"ಬಾಟಲಿ ಮೇಲೆ ಕೆಲವು ಮಾಹಿತಿ ಕಾಣಿಸುತ್ತಿಲ್ಲ: {', '.join(missing_label_fields)}."
                if missing_label_fields
                else "ಬಾಟಲಿಯ ಮೇಲೆ ನೋಂದಣಿ, ಬ್ಯಾಚ್ ಸಂಖ್ಯೆ ಮತ್ತು ಅವಧಿ ಮುಕ್ತಾಯ ದಿನಾಂಕ ಕಾಣಿಸುತ್ತಿದೆ."
            )
        ),
    }

    # Layer 2: QR Extraction & Bottle Comparison
    qr = parse_qr_payload(qr_payload)
    label_vs_qr_conflicts: list[str] = []
    if qr["present"]:
        if qr["batch"] and batch_number and str(qr["batch"]).strip().lower() != batch_number.strip().lower():
            label_vs_qr_conflicts.append(
                f"QR batch ({qr['batch']}) does not match printed bottle batch ({batch_number})."
            )
        if qr["expiry"] and expiry_date and not _dates_match(str(qr["expiry"]), expiry_date):
            label_vs_qr_conflicts.append(
                f"QR expiry ({qr['expiry']}) does not match printed bottle expiry ({expiry_date})."
            )

    layer2 = {
        "name": "Layer 2 — QR & Batch Comparison",
        "qr_detected": bool(qr["present"]),
        "parsed_qr": qr,
        "status": "MISMATCH" if label_vs_qr_conflicts else ("EXTRACTED" if qr["present"] else "NO_QR"),
        "conflicts": label_vs_qr_conflicts,
        "details_en": (
            " ".join(label_vs_qr_conflicts)
            if label_vs_qr_conflicts
            else (
                f"QR code parsed ({qr['format']}) and aligns with printed label fields."
                if qr["present"]
                else "No QR payload scanned/entered yet. (Missing QR does NOT mean the bottle is fake.)"
            )
        ),
        "details_kn": (
            "QR ಕೋಡ್ ಮತ್ತು ಬಾಟಲಿ ಮೇಲಿನ ಬ್ಯಾಚ್/ದಿನಾಂಕ ಮಾಹಿತಿ ಹೊಂದಾಣಿಕೆಯಾಗುತ್ತಿಲ್ಲ."
            if label_vs_qr_conflicts
            else (
                "QR ಕೋಡ್ ಓದಲಾಗಿದೆ ಮತ್ತು ಬಾಟಲಿ ಲೇಬಲ್‌ನೊಂದಿಗೆ ಹೊಂದಾಣಿಕೆಯಾಗುತ್ತಿದೆ."
                if qr["present"]
                else "QR ಕೋಡ್ ಸ್ಕ್ಯಾನ್ ಆಗಿಲ್ಲ. (QR ಇಲ್ಲದಿರುವುದು ನಕಲಿ ಎಂದು ಅರ್ಥವಲ್ಲ.)"
            )
        ),
    }

    # Layer 3: Participating Manufacturer Check ([DEMO] registry)
    uid = str(qr.get("uid") or "").strip()
    reg_record = DEMO_MANUFACTURER_REGISTRY.get(uid) if uid else None
    mfg_conflicts: list[str] = []

    if label_vs_qr_conflicts:
        mfg_conflicts.extend(label_vs_qr_conflicts)

    if reg_record:
        if batch_number and reg_record["batch_number"].lower() != batch_number.strip().lower():
            mfg_conflicts.append(
                f"Manufacturer [DEMO] batch is '{reg_record['batch_number']}', bottle shows '{batch_number}'."
            )
        if expiry_date and not _dates_match(reg_record["expiry_date"], expiry_date):
            mfg_conflicts.append(
                f"Manufacturer [DEMO] expiry is '{reg_record['expiry_date']}', bottle shows '{expiry_date}'."
            )
        if product_name:
            pn = product_name.lower()
            if reg_record["product_name"].lower() not in pn and reg_record["brand_name"].lower() not in pn and pn not in reg_record["product_name"].lower():
                mfg_conflicts.append(
                    f"Manufacturer [DEMO] UID belongs to '{reg_record['product_name']}', not '{product_name}'."
                )

    if is_expired or mfg_conflicts:
        overall_status = "MISMATCH"
        headline_en = "MISMATCH — Traceability Conflict Detected"
        headline_kn = "ಹೊಂದಾಣಿಕೆ ತಪ್ಪು — ಬ್ಯಾಚ್ ಅಥವಾ ಅವಧಿ ವ್ಯತ್ಯಾಸ ಕಂಡುಬಂದಿದೆ"
        summary_en = (
            ("Expired label detected. " if is_expired else "")
            + " ".join(mfg_conflicts)
            + " Do not assume product integrity; check with an authorised agro-dealer or manufacturer."
        ).strip()
        summary_kn = (
            "ಬಾಟಲಿಯ ಮೇಲಿನ ಮಾಹಿತಿ ಮತ್ತು QR/ತಯಾರಕರ ದಾಖಲೆಗೆ ವ್ಯತ್ಯಾಸ ಕಂಡುಬಂದಿದೆ ಅಥವಾ ಅವಧಿ ಮುಗಿದಿದೆ. ದಯವಿಟ್ಟು ಅಧಿಕೃತ ಮಾರಾಟಗಾರರೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿ."
        )
        layer3_status = "CONFLICT"
    elif reg_record:
        overall_status = "MATCH"
        headline_en = "MATCH — [DEMO] Manufacturer Batch & UID Match"
        headline_kn = "ಹೊಂದಾಣಿಕೆಯಾಗಿದೆ — [DEMO] ತಯಾರಕರ ಬ್ಯಾಚ್ ದಾಖಲೆ ಸರಿ ಇದೆ"
        summary_en = (
            f"QR item ID '{uid}' matches the [DEMO] participating manufacturer record for "
            f"{reg_record['product_name']} (Batch {reg_record['batch_number']}, Exp {reg_record['expiry_date']}). "
            "Important: A valid QR match does NOT prove the liquid inside is genuine — copied QR codes can be reused without live duplicate-scan tracking."
        )
        summary_kn = (
            f"QR ಸಂಖ್ಯೆ '{uid}' [DEMO] ತಯಾರಕರ ಬ್ಯಾಚ್ ({reg_record['batch_number']}) ದಾಖಲೆಯೊಂದಿಗೆ ಹೊಂದಾಣಿಕೆಯಾಗಿದೆ. "
            "ಗಮನಿಸಿ: QR ಹೊಂದಾಣಿಕೆ ಎಂದರೆ ಒಳಗಿನ ದ್ರವ ಶುದ್ಧವಾಗಿದೆ ಎಂದು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ (ನಕಲು QR ಸಾಧ್ಯತೆ ಇರುತ್ತದೆ)."
        )
        layer3_status = "DEMO_MATCH"
    else:
        overall_status = "UNVERIFIED"
        headline_en = "UNVERIFIED — No Participating Manufacturer API Record"
        headline_kn = "ಪರಿಶೀಲಿಸಲಾಗಲಿಲ್ಲ — ತಯಾರಕರ ಆನ್‌ಲೈನ್ ದೃಢೀಕರಣ ಲಭ್ಯವಿಲ್ಲ"
        summary_en = (
            "No participating manufacturer authentication record matched this QR/batch. "
            "Because India currently has no open nationwide authentication API for every pesticide bottle, "
            "KrishiKavach reports UNVERIFIED (never 'Fake') when an authoritative response is unavailable."
        )
        summary_kn = (
            "ಈ ಬಾಟಲಿಗೆ ತಯಾರಕರ ಆನ್‌ಲೈನ್ ದೃಢೀಕರಣ ಲಭ್ಯವಿಲ್ಲ. ಅಧಿಕೃತ ತಯಾರಕರ ಸೇವೆ ಇಲ್ಲದಿರುವುದರಿಂದ "
            "ಕೃಷಿಕವಚ ಇದನ್ನು 'ನಕಲಿ' ಎಂದು ಹೇಳುವುದಿಲ್ಲ, ಬದಲಿಗೆ 'ಪರಿಶೀಲಿಸಲಾಗಲಿಲ್ಲ' ಎಂದು ತೋರಿಸುತ್ತದೆ."
        )
        layer3_status = "UNAVAILABLE"

    layer3 = {
        "name": "Layer 3 — Participating Manufacturer Check ([DEMO] Prototype)",
        "status": layer3_status,
        "matched_record": reg_record,
        "is_demo_registry": True,
        "conflicts": mfg_conflicts,
    }

    return {
        "overall_status": overall_status,
        "headline_en": headline_en,
        "headline_kn": headline_kn,
        "summary_en": summary_en,
        "summary_kn": summary_kn,
        "is_expired": is_expired,
        "claims_genuine_liquid": False,
        "layers": [layer1, layer2, layer3],
        "regulatory_context": REGULATORY_CONTEXT,
    }
