"""Official CIB&RC PDF / Regulatory Leaflet Auto-Ingestor Service.

Parses official PDFs or text leaflets into strict Pydantic staging schemas for
Administrator review before committing into the verified SQLite knowledge base.
Never invents missing numeric dosages or PHI values.
"""

from __future__ import annotations

import base64
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from io import BytesIO
from typing import Optional

from pypdf import PdfReader

from .ai_engine import _call_groq_json, _get_http_client
from .config import get_settings
from .models import AdminIngestCommitRequest, IngestedProductItem, IngestedUseItem


CROP_KN_MAP = {
    "tomato": "ಟೊಮೆಟೊ",
    "paddy": "ಭತ್ತ",
    "rice": "ಭತ್ತ",
    "cotton": "ಹತ್ತಿ",
    "potato": "ಆಲೂಗಡ್ಡೆ",
    "chilli": "ಮೆಣಸಿನಕಾಯಿ",
    "okra": "ಬೆಂಡೆಕಾಯಿ",
    "brinjal": "ಬದನೆಕಾಯಿ",
    "banana": "ಬಾಳೆ",
    "grapes": "ದ್ರಾಕ್ಷಿ",
    "mango": "ಮಾವು",
    "maize": "ಮೆಕ್ಕೆಜೋಳ",
}

PEST_KN_MAP = {
    "fruit borer": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
    "stem borer": "ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು",
    "pod borer": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
    "aphids": "ಹೇನು",
    "aphids and jassids": "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು",
    "jassids": "ಜಿಗಿಹುಳು",
    "thrips": "ನುಸಿ / ಥ್ರಿಪ್ಸ್",
    "whitefly": "ಬಿಳಿನೊಣ",
    "brown planthopper": "ಕಂದು ಜಿಗಿಹುಳು",
    "early blight": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ",
    "late blight": "ತಡವಾದ ಅಂಗಮಾರಿ ರೋಗ",
    "leaf spot": "ಎಲೆ ಚುಕ್ಕೆ ರೋಗ",
    "powdery mildew": "ಬೂದಿ ರೋಗ",
    "anthracnose": "ಅಂಥ್ರಾಕ್ನೋಸ್ ರೋಗ",
}


SAMPLE_CIBRC_BULLETIN_TEXT = """Publisher: CIB&RC / State Agriculture University Sample Bulletin
Document Title: Approved Fungicides & Insecticides Reference Leaflet (2026)
Publication Date: 2026-10-15
Version: 2026.2

Product: Carbendazim 12% + Mancozeb 63% WP | Brands: Saaf, Companion | Active: Carbendazim, Mancozeb | Formulation: 12% + 63% WP | Concentration: 75% total | Toxicity: Blue
- Crop: Potato | Pest: Late Blight | Dosage: 2.0 g/L | Water: 500 L/ha | PHI: 20 days | Conditions: Mix into smooth paste before pouring into sprayer tank.
- Crop: Tomato | Pest: Early Blight | Dosage: 2.0 g/L | Water: 500 L/ha | PHI: 10 days | Conditions: Spray at first appearance of leaf spots.
PPE: Dust mask, Chemical-resistant gloves, Protective goggles, Long-sleeved shirt
First Aid: Wash eyes and skin with clean water for 15 minutes; seek medical help if swallowed.

Product: Thiamethoxam 25% WG | Brands: Actara, Maxima | Active: Thiamethoxam | Formulation: 25% WG | Concentration: 25% w/w | Toxicity: Blue
- Crop: Paddy | Pest: Brown Planthopper | Dosage: 100 g/ha | Water: 500 L/ha | PHI: 14 days | Conditions: Avoid spraying during active bee foraging.
- Crop: Cotton | Pest: Aphids and Jassids | Dosage: 0.4 g/L | Water: 500 L/ha | PHI: 21 days | Conditions: Spray evenly on underside of leaves.
PPE: Nitrile gloves, Mask, Long trousers and full-sleeve shirt
First Aid: Move to fresh air; wash skin with soap and water.

Product: Emamectin Benzoate 5% SG | Brands: Proclaim, EM-1 | Active: Emamectin Benzoate | Formulation: 5% SG | Concentration: 5% w/w | Toxicity: Yellow
- Crop: Tomato | Pest: Fruit Borer | Dosage: 0.4 g/L | Water: 500 L/ha | PHI: 3 days | Conditions: Spray during early larval stage in cool morning/evening.
- Crop: Chilli | Pest: Fruit Borer | Dosage: 0.4 g/L | Water: 500 L/ha | PHI: 3 days | Conditions: Do not mix with strongly alkaline sprays.
PPE: Chemical gloves, Protective eyewear, Mask, Full protective clothing
First Aid: Seek immediate medical attention if swallowed; wash contaminated skin thoroughly.
"""


async def extract_text_from_upload(file_bytes: bytes, filename: str) -> tuple[str, str]:
    """Extract text from .pdf or .txt/.csv upload cleanly."""
    fname = (filename or "").lower()
    if fname.endswith(".pdf"):
        text_parts: list[str] = []
        try:
            reader = PdfReader(BytesIO(file_bytes))
            for page in reader.pages[:25]:
                txt = page.extract_text() or ""
                if txt.strip():
                    text_parts.append(txt.strip())
        except Exception:
            pass

        combined = "\n\n".join(text_parts).strip()
        if len(combined) >= 40:
            return combined, "pypdf-text-extractor"

        # Scanned image PDF fallback via Gemini multimodal PDF reader
        settings = get_settings()
        if settings.ocr_api_key:
            try:
                b64 = base64.b64encode(file_bytes).decode("ascii")
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {
                                    "text": "Extract all pesticide tables, product names, formulations, crops, pests, dosages, PHI days, toxicity bands, PPE, and source dates verbatim from this PDF."
                                },
                                {"inlineData": {"mimeType": "application/pdf", "data": b64}},
                            ]
                        }
                    ],
                    "generationConfig": {"temperature": 0},
                }
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent"
                client = _get_http_client()
                resp = await client.post(url, params={"key": settings.ocr_api_key}, json=payload, timeout=25.0)
                resp.raise_for_status()
                parts = resp.json()["candidates"][0]["content"]["parts"]
                gem_text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
                if gem_text:
                    return gem_text, f"gemini-pdf-ocr:{settings.ocr_model}"
            except Exception:
                pass

        return combined, "pypdf-empty-fallback"

    return file_bytes.decode("utf-8", errors="replace"), "plain-text"


def _deterministic_parse_leaflet(raw_text: str) -> dict:
    """Deterministic fallback parser for structured CIB&RC/University leaflets when offline or no LLM."""
    today = datetime.now(timezone.utc).date().isoformat()
    pub_match = re.search(r"Publisher:\s*(.+)", raw_text, re.IGNORECASE)
    title_match = re.search(r"Document Title:\s*(.+)", raw_text, re.IGNORECASE)
    date_match = re.search(r"Publication Date:\s*(\d{4}-\d{2}-\d{2})", raw_text, re.IGNORECASE)
    ver_match = re.search(r"Version:\s*(.+)", raw_text, re.IGNORECASE)

    products: list[dict] = []
    blocks = re.split(r"(?=^Product:\s*)", raw_text, flags=re.IGNORECASE | re.MULTILINE)
    for blk in blocks:
        pm = re.search(r"Product:\s*([^|\n]+)", blk, re.IGNORECASE)
        if not pm:
            continue
        pname = pm.group(1).strip()
        fm = re.search(r"Formulation:\s*([^|\n]+)", blk, re.IGNORECASE)
        bm = re.search(r"Brands:\s*([^|\n]+)", blk, re.IGNORECASE)
        am = re.search(r"Active:\s*([^|\n]+)", blk, re.IGNORECASE)
        cm = re.search(r"Concentration:\s*([^|\n]+)", blk, re.IGNORECASE)
        tm = re.search(r"Toxicity:\s*(Red|Yellow|Blue|Green)", blk, re.IGNORECASE)
        ppe_m = re.search(r"PPE:\s*(.+)", blk, re.IGNORECASE)
        fa_m = re.search(r"First Aid:\s*(.+)", blk, re.IGNORECASE)

        uses: list[dict] = []
        for line in blk.splitlines():
            if "Crop:" not in line:
                continue
            c_m = re.search(r"Crop:\s*([^|\n]+)", line, re.IGNORECASE)
            p_m = re.search(r"Pest:\s*([^|\n]+)", line, re.IGNORECASE)
            d_m = re.search(r"Dosage:\s*([\d.]+)\s*(ml/L|g/L|ml/tank|g/tank|ml/ha|g/ha)", line, re.IGNORECASE)
            w_m = re.search(r"Water:\s*([\d.]+)", line, re.IGNORECASE)
            phi_m = re.search(r"PHI:\s*(\d+)", line, re.IGNORECASE)
            cond_m = re.search(r"Conditions:\s*([^|\n]+)", line, re.IGNORECASE)
            prohib = "prohibit" in line.lower() or "banned" in line.lower()
            if c_m and p_m:
                crop_val = c_m.group(1).strip()
                pest_val = p_m.group(1).strip()
                unit_val = d_m.group(2) if d_m else None
                uses.append(
                    {
                        "crop": crop_val,
                        "crop_kn": CROP_KN_MAP.get(crop_val.lower(), crop_val),
                        "pest": pest_val,
                        "pest_kn": PEST_KN_MAP.get(pest_val.lower(), pest_val),
                        "dosage_value": float(d_m.group(1)) if d_m else None,
                        "dosage_unit": unit_val,
                        "water_volume_l_per_ha": float(w_m.group(1)) if w_m else 500.0,
                        "treated_area_required": bool(unit_val and unit_val.endswith("/ha")),
                        "application_conditions": cond_m.group(1).strip() if cond_m else "Follow label instructions.",
                        "application_conditions_kn": "",
                        "phi_days": int(phi_m.group(1)) if phi_m else None,
                        "is_prohibited": prohib,
                    }
                )

        products.append(
            {
                "product_name": pname,
                "brand_names": [b.strip() for b in bm.group(1).split(",") if b.strip()] if bm else [pname],
                "formulation": fm.group(1).strip() if fm else "Unknown",
                "active_ingredients": [a.strip() for a in am.group(1).split(",") if a.strip()] if am else [pname],
                "concentration": cm.group(1).strip() if cm else "",
                "manufacturer": "CIB&RC Document Import",
                "registration_information": "Imported from Document",
                "toxicity_band": tm.group(1).capitalize() if tm else "Unknown",
                "approved_uses": uses,
                "ppe": [x.strip() for x in ppe_m.group(1).split(",") if x.strip()] if ppe_m else [],
                "first_aid": [fa_m.group(1).strip()] if fa_m else [],
            }
        )

    return {
        "publisher": pub_match.group(1).strip() if pub_match else "CIB&RC Official Document",
        "document_title": title_match.group(1).strip() if title_match else "Uploaded Pesticide Regulatory Leaflet",
        "document_url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
        "publication_date": date_match.group(1) if date_match else today,
        "document_version": ver_match.group(1).strip() if ver_match else "1.0",
        "products": products,
    }


async def parse_regulatory_document(raw_text: str) -> dict:
    """Use Groq AI to parse any official CIB&RC / University text into structured JSON for Admin review."""
    today = datetime.now(timezone.utc).date().isoformat()
    sys_prompt = (
        "You are an expert agricultural regulatory data extractor for India (CIB&RC). "
        "Extract every pesticide product and its crop/pest approved or prohibited uses from the document text. "
        "Return ONLY valid JSON matching this schema:\n"
        "{\n"
        '  "publisher": string,\n'
        '  "document_title": string,\n'
        '  "document_url": string,\n'
        '  "publication_date": "YYYY-MM-DD",\n'
        '  "document_version": string,\n'
        '  "products": [\n'
        "    {\n"
        '      "product_name": string,\n'
        '      "brand_names": [string],\n'
        '      "formulation": string,\n'
        '      "active_ingredients": [string],\n'
        '      "concentration": string,\n'
        '      "toxicity_band": "Red"|"Yellow"|"Blue"|"Green"|"Unknown",\n'
        '      "ppe": [string],\n'
        '      "first_aid": [string],\n'
        '      "approved_uses": [\n'
        "        {\n"
        '          "crop": string,\n'
        '          "pest": string,\n'
        '          "dosage_value": number|null,\n'
        '          "dosage_unit": "ml/L"|"g/L"|"ml/tank"|"g/tank"|"ml/ha"|"g/ha"|null,\n'
        '          "water_volume_l_per_ha": number|null,\n'
        '          "phi_days": integer|null,\n'
        '          "is_prohibited": boolean,\n'
        '          "prohibition_reason": string|null,\n'
        '          "application_conditions": string\n'
        "        }\n"
        "      ]\n"
        "    }\n"
        "  ]\n"
        "}\n"
        "STRICT RULES: Never invent dosage numbers, units, or PHI days. If PHI or dosage is missing in the text, set it to null. "
        f"If publication_date is missing, use '{today}'."
    )

    ai_parsed = await _call_groq_json(sys_prompt, raw_text[:12000], timeout_s=15.0)
    used_llm = False
    candidate = ai_parsed if (ai_parsed and isinstance(ai_parsed.get("products"), list) and ai_parsed["products"]) else None
    if candidate:
        used_llm = True
    else:
        candidate = _deterministic_parse_leaflet(raw_text)

    # Validate & normalize through strict Pydantic schemas
    valid_products: list[IngestedProductItem] = []
    allowed_units = {"ml/L", "g/L", "ml/tank", "g/tank", "ml/ha", "g/ha"}
    for p in candidate.get("products", []):
        uses_clean: list[IngestedUseItem] = []
        for u in p.get("approved_uses", []):
            unit = u.get("dosage_unit")
            if unit not in allowed_units:
                unit = None
            dosage_val = u.get("dosage_value") if unit else None
            if dosage_val is not None and dosage_val <= 0:
                dosage_val = None
            crop_name = str(u.get("crop") or "").strip()
            pest_name = str(u.get("pest") or "").strip()
            if not crop_name or not pest_name:
                continue
            uses_clean.append(
                IngestedUseItem(
                    crop=crop_name,
                    crop_kn=u.get("crop_kn") or CROP_KN_MAP.get(crop_name.lower(), crop_name),
                    pest=pest_name,
                    pest_kn=u.get("pest_kn") or PEST_KN_MAP.get(pest_name.lower(), pest_name),
                    dosage_value=dosage_val,
                    dosage_unit=unit,
                    water_volume_l_per_ha=u.get("water_volume_l_per_ha") or 500.0,
                    treated_area_required=bool(unit and unit.endswith("/ha")),
                    application_conditions=str(u.get("application_conditions") or "Follow label instructions."),
                    application_conditions_kn=str(u.get("application_conditions_kn") or ""),
                    phi_days=u.get("phi_days"),
                    is_prohibited=bool(u.get("is_prohibited", False)),
                    prohibition_reason=u.get("prohibition_reason"),
                )
            )
        if not p.get("product_name"):
            continue
        tox = str(p.get("toxicity_band") or "Unknown").capitalize()
        if tox not in {"Red", "Yellow", "Blue", "Green", "Unknown"}:
            tox = "Unknown"
        valid_products.append(
            IngestedProductItem(
                product_name=str(p["product_name"]).strip(),
                brand_names=[str(b).strip() for b in (p.get("brand_names") or []) if str(b).strip()],
                formulation=str(p.get("formulation") or "Unknown").strip(),
                active_ingredients=[str(a).strip() for a in (p.get("active_ingredients") or [p["product_name"]]) if str(a).strip()],
                concentration=str(p.get("concentration") or "").strip(),
                toxicity_band=tox,  # type: ignore[arg-type]
                approved_uses=uses_clean,
                ppe=[str(x).strip() for x in (p.get("ppe") or []) if str(x).strip()],
                first_aid=[str(x).strip() for x in (p.get("first_aid") or []) if str(x).strip()],
            )
        )

    pub_date = str(candidate.get("publication_date") or today)
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", pub_date):
        pub_date = today

    return {
        "used_llm": used_llm,
        "ai_model": get_settings().ai_model if used_llm else "deterministic-leaflet-parser",
        "publisher": str(candidate.get("publisher") or "CIB&RC Official Document"),
        "document_title": str(candidate.get("document_title") or "Imported Regulatory Leaflet"),
        "document_url": str(candidate.get("document_url") or "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides"),
        "publication_date": pub_date,
        "document_version": str(candidate.get("document_version") or "1.0"),
        "products": [p.model_dump() for p in valid_products],
    }


def commit_ingested_records(conn: sqlite3.Connection, payload: AdminIngestCommitRequest) -> dict:
    """Commit Admin-reviewed extracted records atomically into sources, products, approved_uses & safety."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today_iso = datetime.now(timezone.utc).date().isoformat()
    src_id = f"src-ing-{uuid.uuid4().hex[:8]}"

    conn.execute(
        """
        INSERT INTO sources (id, publisher, document_title, document_url, publication_date, checked_at, document_version)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            src_id,
            payload.publisher,
            payload.document_title,
            payload.document_url,
            payload.publication_date,
            today_iso,
            payload.document_version,
        ),
    )

    products_imported = 0
    uses_imported = 0
    safety_imported = 0

    for item in payload.products:
        prod_id = f"prod-{uuid.uuid4().hex[:8]}"
        conn.execute(
            """
            INSERT INTO products
            (id, product_name, brand_names_json, formulation, active_ingredients_json, concentration,
             manufacturer, registration_information, calibrated_cap_ml, source_id, verified_at,
             record_status, is_demo, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'VERIFIED', 0, ?, ?)
            """,
            (
                prod_id,
                item.product_name,
                json.dumps(item.brand_names or [item.product_name]),
                item.formulation,
                json.dumps(item.active_ingredients or [item.product_name]),
                item.concentration or item.formulation,
                item.manufacturer,
                item.registration_information,
                item.calibrated_cap_ml,
                src_id,
                today_iso,
                now_iso,
                now_iso,
            ),
        )
        products_imported += 1

        for u in item.approved_uses:
            use_id = f"use-{uuid.uuid4().hex[:8]}"
            crop_kn = u.crop_kn or CROP_KN_MAP.get(u.crop.lower(), u.crop)
            pest_kn = u.pest_kn or PEST_KN_MAP.get(u.pest.lower(), u.pest)
            conn.execute(
                """
                INSERT INTO approved_uses
                (id, product_id, crop, crop_kn, pest, pest_kn, dosage_value, dosage_unit,
                 water_volume_l_per_ha, treated_area_required, application_conditions,
                 application_conditions_kn, phi_days, is_prohibited, prohibition_reason,
                 prohibition_reason_kn, source_id, verification_status, verified_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'VERIFIED', ?)
                """,
                (
                    use_id,
                    prod_id,
                    u.crop,
                    crop_kn,
                    u.pest,
                    pest_kn,
                    u.dosage_value,
                    u.dosage_unit,
                    u.water_volume_l_per_ha,
                    1 if u.treated_area_required else 0,
                    u.application_conditions or "Follow verified label instructions.",
                    u.application_conditions_kn or u.application_conditions or "ಲೇಬಲ್ ಸೂಚನೆಗಳನ್ನು ಪಾಲಿಸಿ.",
                    u.phi_days,
                    1 if u.is_prohibited else 0,
                    u.prohibition_reason,
                    u.prohibition_reason_kn,
                    src_id,
                    today_iso,
                ),
            )
            uses_imported += 1

        if item.toxicity_band != "Unknown" or item.ppe or item.first_aid or item.label_warnings:
            safe_id = f"safe-{uuid.uuid4().hex[:8]}"
            warnings = item.label_warnings or [f"Toxicity Band: {item.toxicity_band}. Follow label warnings."]
            precautions = item.precautions or ["Do not eat, drink, or smoke while mixing or spraying."]
            first_aid = item.first_aid or ["Wash skin/eyes with clean water and seek urgent medical help if exposed."]
            ppe = item.ppe or ["Protective gloves, mask, and full-sleeve clothing"]
            conn.execute(
                """
                INSERT INTO safety_information
                (id, product_id, toxicity_band, label_warnings_json, label_warnings_kn_json,
                 ppe_json, ppe_kn_json, precautions_json, precautions_kn_json,
                 first_aid_json, first_aid_kn_json, source_id, verified_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    safe_id,
                    prod_id,
                    item.toxicity_band,
                    json.dumps(warnings),
                    json.dumps(warnings),
                    json.dumps(ppe),
                    json.dumps(ppe),
                    json.dumps(precautions),
                    json.dumps(precautions),
                    json.dumps(first_aid),
                    json.dumps(first_aid),
                    src_id,
                    today_iso,
                ),
            )
            safety_imported += 1

    return {
        "status": "committed",
        "source_id": src_id,
        "products_imported": products_imported,
        "approved_uses_imported": uses_imported,
        "safety_records_imported": safety_imported,
        "verified_at": today_iso,
    }
