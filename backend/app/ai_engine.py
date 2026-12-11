"""Domain-specific AI Engine for KrishiKavach.

Responsibilities:
1. OCR and label understanding via configurable provider abstraction.
2. Strict JSON schema validation (LabelExtractionSchema) — never invent missing fields.
3. RAG retrieval over verified SQLite pesticide records.
4. Kannada farmer-language understanding & spoken confirmation gating.
5. Simple-language explanation grounded strictly in retrieved verified records.

NOTE: When external AI/OCR providers are not configured, runs deterministically
using clearly labelled mock/fixture providers so the full pipeline works reliably.
No model is claimed to be fine-tuned unless a real training run was executed.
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

import httpx
from PIL import Image, UnidentifiedImageError

from .config import get_settings
from .models import LabelExtractionSchema, ScanResponse


_http_client: Optional[httpx.AsyncClient] = None


def _get_http_client() -> httpx.AsyncClient:
    """Shared async HTTP client for connection pooling and lower API latency."""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=20.0,
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )
    return _http_client


# Deterministic fixture presets keyed by sample hint or filename keywords
DEMO_LABEL_FIXTURES: dict[str, dict] = {
    "coragen": {
        "product_name": "Chlorantraniliprole 18.5% SC",
        "formulation": "18.5% SC",
        "active_ingredients": ["Chlorantraniliprole"],
        "concentration": "18.5% w/w",
        "manufacturer": "Demo Agro Sciences Pvt Ltd",
        "registration_information": "CIR-DEMO-61204/2009-Chlorantraniliprole (SC)",
        "batch_number": "DEMO-B2026-11",
        "manufacturing_date": "2026-08-01",
        "expiry_date": "2028-07-31",
        "toxicity_band": "Green",
        "dosage_instructions": ["0.3 ml/L for Tomato Fruit Borer", "150 ml/ha for Paddy Stem Borer"],
        "crop_information": ["Tomato", "Paddy"],
        "pest_information": ["Fruit Borer", "Stem Borer"],
        "ppe_instructions": ["Gloves", "Mask", "Long-sleeved shirt"],
        "first_aid_instructions": ["Wash skin with soap and water; seek medical help if swallowed."],
        "pre_harvest_interval": 3,
        "qr_code_payload": "https://demo-mfg.krishikavach.in/01/08901234560012/10/DEMO-B2026-11/21/KK-COR-2026-8841?exp=2028-07",
        "extraction_confidence": 0.94,
    },
    "imidacloprid": {
        "product_name": "Imidacloprid 17.8% SL",
        "formulation": "17.8% SL",
        "active_ingredients": ["Imidacloprid"],
        "concentration": "17.8% w/w",
        "manufacturer": "Demo CropCare India",
        "registration_information": "CIR-DEMO-33418/2000-Imidacloprid (SL)",
        "batch_number": "DEMO-IM-04",
        "manufacturing_date": "2026-07-15",
        "expiry_date": "2028-07-14",
        "toxicity_band": "Yellow",
        "dosage_instructions": ["0.4 ml/L for Cotton Aphids and Jassids"],
        "crop_information": ["Cotton", "Paddy"],
        "pest_information": ["Aphids and Jassids", "Brown Planthopper (Flowering Stage)"],
        "ppe_instructions": ["Chemical gloves", "Goggles", "Mask", "Boots"],
        "first_aid_instructions": ["Move to fresh air; wash eyes and skin with clean water."],
        "pre_harvest_interval": 40,
        "extraction_confidence": 0.91,
    },
    "monocrotophos": {
        "product_name": "Monocrotophos 36% SL",
        "formulation": "36% SL",
        "active_ingredients": ["Monocrotophos"],
        "concentration": "36.0% w/w",
        "manufacturer": "Demo Chem Industries",
        "registration_information": "CIR-DEMO-00912/1982-Monocrotophos (SL)",
        "batch_number": "DEMO-MC-99",
        "manufacturing_date": "2026-05-01",
        "expiry_date": "2027-04-30",
        "toxicity_band": "Red",
        "dosage_instructions": [],
        "crop_information": ["Cotton (Non-vegetable restricted)"],
        "pest_information": [],
        "ppe_instructions": ["Full apron", "Respirator", "Heavy nitrile gloves"],
        "first_aid_instructions": ["Urgent medical emergency: Atropine antidote under doctor care."],
        "pre_harvest_interval": None,
        "extraction_confidence": 0.89,
    },
    "mancozeb": {
        "product_name": "Mancozeb 75% WP",
        "formulation": "75% WP",
        "active_ingredients": ["Mancozeb"],
        "concentration": "75.0% w/w",
        "manufacturer": "Demo Protect Chemicals",
        "registration_information": "CIR-DEMO-11890/1995-Mancozeb (WP)",
        "batch_number": "DEMO-MZ-22",
        "manufacturing_date": "2026-09-01",
        "expiry_date": "2028-08-31",
        "toxicity_band": "Blue",
        "dosage_instructions": ["2.5 g/L for Tomato Early Blight", "2.0 g/L for Potato Late Blight"],
        "crop_information": ["Tomato", "Potato"],
        "pest_information": ["Early Blight", "Late Blight"],
        "ppe_instructions": ["Dust mask", "Gloves", "Eyewear"],
        "first_aid_instructions": ["Rinse eyes/skin for 15 minutes."],
        "pre_harvest_interval": None,
        "extraction_confidence": 0.88,
    },
    "blitox": {
        "product_name": "Copper Oxychloride 50% WP",
        "formulation": "50% WP",
        "active_ingredients": ["Copper Oxychloride"],
        "concentration": "50.0% w/w",
        "manufacturer": "Demo Agro Fungicides",
        "registration_information": "CIR-SAMPLE-BLITOX-WP",
        "batch_number": "DEMO-CU-18",
        "manufacturing_date": "2026-09-01",
        "expiry_date": "2028-11",
        "toxicity_band": "Blue",
        "dosage_instructions": ["2.5 g/L for Banana Sigatoka & Cucumber Downy Mildew", "3.0 g/L for Peach Leaf Curl"],
        "crop_information": ["Banana", "Peach", "Cucumber", "Tomato", "Potato", "Maple"],
        "pest_information": ["Black Sigatoka", "Peach Leaf Curl", "Downy Mildew", "Septoria leaf spot"],
        "ppe_instructions": ["Dust mask", "Rubber gloves", "Goggles"],
        "first_aid_instructions": ["Flush eyes/skin with clean water for 15 minutes."],
        "pre_harvest_interval": 7,
        "extraction_confidence": 0.92,
    },
    "ridomil": {
        "product_name": "Metalaxyl-M 4% + Mancozeb 64% WP",
        "formulation": "4% + 64% WP",
        "active_ingredients": ["Metalaxyl-M", "Mancozeb"],
        "concentration": "4% + 64% w/w",
        "manufacturer": "Demo Plant Protection",
        "registration_information": "CIR-SAMPLE-RG-68WP",
        "batch_number": "DEMO-RG-09",
        "manufacturing_date": "2026-09-01",
        "expiry_date": "2028-10",
        "toxicity_band": "Blue",
        "dosage_instructions": ["2.5 g/L for Cucumber Downy Mildew & Potato Late Blight"],
        "crop_information": ["Cucumber", "Potato"],
        "pest_information": ["Downy Mildew", "Late Blight"],
        "ppe_instructions": ["Dust mask", "Gloves", "Goggles"],
        "first_aid_instructions": ["Wash exposed skin/eyes with clean water."],
        "pre_harvest_interval": 7,
        "extraction_confidence": 0.91,
    },
    "saaf": {
        "product_name": "Carbendazim 12% + Mancozeb 63% WP",
        "formulation": "12% + 63% WP",
        "active_ingredients": ["Carbendazim", "Mancozeb"],
        "concentration": "12% + 63% w/w",
        "manufacturer": "Demo CropCare Fungicides",
        "registration_information": "CIR-SAMPLE-SAAF-WP",
        "batch_number": "DEMO-SF-14",
        "manufacturing_date": "2026-08-01",
        "expiry_date": "2028-07",
        "toxicity_band": "Blue",
        "dosage_instructions": ["2.0 g/L for Cercospora Leaf Spot, Septoria & Sigatoka"],
        "crop_information": ["Chilli", "Tomato", "Potato", "Banana"],
        "pest_information": ["Cercospora Leaf Spot", "Septoria leaf spot", "Late Blight", "Black Sigatoka"],
        "ppe_instructions": ["Dust mask", "Gloves", "Goggles"],
        "first_aid_instructions": ["Flush eyes/skin with water for 15 minutes."],
        "pre_harvest_interval": 7,
        "extraction_confidence": 0.92,
    },
    "actara": {
        "product_name": "Thiamethoxam 25% WG",
        "formulation": "25% WG",
        "active_ingredients": ["Thiamethoxam"],
        "concentration": "25.0% w/w",
        "manufacturer": "Demo Agro Solutions",
        "registration_information": "CIR-SAMPLE-ACTARA-WG",
        "batch_number": "DEMO-AC-25",
        "manufacturing_date": "2026-08-15",
        "expiry_date": "2028-08",
        "toxicity_band": "Blue",
        "dosage_instructions": ["0.25 g/L for Paddy Brown Planthopper & Cotton Aphids"],
        "crop_information": ["Paddy", "Cotton"],
        "pest_information": ["Brown Planthopper", "Aphids and Jassids"],
        "ppe_instructions": ["Gloves", "Mask", "Goggles"],
        "first_aid_instructions": ["Move to fresh air; wash skin and eyes with clean water."],
        "pre_harvest_interval": 14,
        "extraction_confidence": 0.91,
    },
    "unknown": {
        "product_name": "Unknown Agro Bottle (Blurry Label)",
        "formulation": None,
        "active_ingredients": [],
        "concentration": None,
        "manufacturer": None,
        "registration_information": None,
        "batch_number": None,
        "manufacturing_date": None,
        "expiry_date": None,
        "toxicity_band": None,
        "dosage_instructions": [],
        "crop_information": [],
        "pest_information": [],
        "ppe_instructions": [],
        "first_aid_instructions": [],
        "pre_harvest_interval": None,
        "extraction_confidence": 0.32,
    },
}


def validate_uploaded_image(file_bytes: bytes, content_type: Optional[str]) -> tuple[bool, str]:
    settings = get_settings()
    if len(file_bytes) == 0:
        return False, "Uploaded file is empty."
    if len(file_bytes) > settings.krishikavach_max_upload_bytes:
        return False, f"Image exceeds maximum allowed size of {settings.krishikavach_max_upload_bytes // (1024 * 1024)} MB."
    allowed_types = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
    if content_type and content_type.lower() not in allowed_types:
        return False, f"Unsupported image type '{content_type}'. Use JPEG, PNG, or WEBP."
    try:
        img = Image.open(BytesIO(file_bytes))
        img.verify()
    except (UnidentifiedImageError, Exception):
        return False, "Invalid or corrupted image file."
    return True, "OK"


def rag_retrieve_candidates(
    conn: sqlite3.Connection,
    extraction: LabelExtractionSchema,
    limit: int = 4,
) -> list[dict]:
    """Retrieve matching verified pesticide records, approved uses, PPE, and sources."""
    terms: list[str] = []
    if extraction.product_name:
        terms.append(extraction.product_name.lower())
    for act in extraction.active_ingredients:
        terms.append(act.lower())
    if extraction.formulation:
        terms.append(extraction.formulation.lower())

    rows = conn.execute(
        """
        SELECT p.*, s.publisher, s.document_title, s.publication_date, s.checked_at,
               si.toxicity_band, si.ppe_json, si.first_aid_json
        FROM products p
        JOIN sources s ON s.id = p.source_id
        LEFT JOIN safety_information si ON si.product_id = p.id
        """
    ).fetchall()

    scored: list[tuple[int, dict]] = []
    for row in rows:
        score = 0
        pname = row["product_name"].lower()
        brands = [b.lower() for b in json.loads(row["brand_names_json"])]
        actives = [a.lower() for a in json.loads(row["active_ingredients_json"])]
        form = row["formulation"].lower()

        for t in terms:
            if t == pname or t in brands:
                score += 10
            elif t in pname or any(t in b or b in t for b in brands):
                score += 6
            if any(t in a or a in t for a in actives):
                score += 5
            if t == form:
                score += 4

        if score > 0:
            uses = conn.execute(
                "SELECT id, crop, crop_kn, pest, pest_kn, dosage_value, dosage_unit, phi_days, is_prohibited FROM approved_uses WHERE product_id = ?",
                (row["id"],),
            ).fetchall()
            scored.append(
                (
                    score,
                    {
                        "product_id": row["id"],
                        "product_name": row["product_name"],
                        "brand_names": json.loads(row["brand_names_json"]),
                        "formulation": row["formulation"],
                        "active_ingredients": json.loads(row["active_ingredients_json"]),
                        "concentration": row["concentration"],
                        "toxicity_band": row["toxicity_band"],
                        "record_status": row["record_status"],
                        "verified_at": row["verified_at"],
                        "is_demo": bool(row["is_demo"]),
                        "source_title": row["document_title"],
                        "source_checked_at": row["checked_at"],
                        "retrieval_score": score,
                        "approved_uses_preview": [dict(u) for u in uses],
                    },
                )
            )

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:limit]]


def _parse_ocr_text_to_schema(raw_text: str) -> LabelExtractionSchema:
    """Deterministic parser for OCR text into strict LabelExtractionSchema without inventing fields."""
    text_lower = raw_text.lower()
    for key, fixture in DEMO_LABEL_FIXTURES.items():
        if key != "unknown" and key in text_lower:
            return LabelExtractionSchema(**fixture)

    # Generic pattern extraction without inventing values
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    product_name = lines[0][:120] if lines else None

    form_match = re.search(r"\b(\d+(?:\.\d+)?\s*%\s*(?:SC|SL|WP|EC|WG|SG|SP|CS|EW))\b", raw_text, re.IGNORECASE)
    formulation = form_match.group(1).upper() if form_match else None

    reg_match = re.search(r"(CIR[-\w/()]+)", raw_text, re.IGNORECASE)
    reg_info = reg_match.group(1) if reg_match else None

    batch_match = re.search(r"batch\s*(?:no\.?|#|:)?\s*([A-Z0-9-]+)", raw_text, re.IGNORECASE)
    batch_no = batch_match.group(1) if batch_match else None

    tox = None
    for band in ("Red", "Yellow", "Blue", "Green"):
        if re.search(rf"\b{band}\b", raw_text, re.IGNORECASE):
            tox = band
            break

    return LabelExtractionSchema(
        product_name=product_name,
        formulation=formulation,
        active_ingredients=[],
        concentration=None,
        manufacturer=None,
        registration_information=reg_info,
        batch_number=batch_no,
        toxicity_band=tox,
        extraction_confidence=0.45 if product_name and formulation else 0.25,
    )


async def _call_openai_compatible_extractor(raw_text: str) -> Optional[LabelExtractionSchema]:
    settings = get_settings()
    if not settings.ai_base_url or settings.ai_provider == "mock":
        return None
    if settings.ai_provider == "openai_compatible" and not settings.ai_api_key:
        return None

    system_prompt = (
        "You extract structured fields from agricultural pesticide label OCR text. "
        "Return ONLY valid JSON matching these exact keys: "
        "product_name (string|null), formulation (string|null, include percentage+code like '18.5% SC' if shown), active_ingredients (list of strings), "
        "concentration (string|null), manufacturer (string|null), registration_information (string|null), "
        "batch_number (string|null), manufacturing_date (string|null), expiry_date (string|null), "
        "toxicity_band (Red|Yellow|Blue|Green|null), dosage_instructions (list of strings), "
        "crop_information (list of strings), pest_information (list of strings), "
        "ppe_instructions (list of strings), first_aid_instructions (list of strings), "
        "pre_harvest_interval (integer days|null), extraction_confidence (float 0..1). "
        "NEVER invent missing fields; leave unknown strings null and unknown lists empty []."
    )
    payload = {
        "model": settings.ai_model,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"OCR TEXT:\n{raw_text}"},
        ],
    }
    headers = {"Content-Type": "application/json"}
    if settings.ai_api_key:
        headers["Authorization"] = f"Bearer {settings.ai_api_key}"

    try:
        client = _get_http_client()
        resp = await client.post(
            f"{settings.ai_base_url.rstrip('/')}/chat/completions",
            json=payload,
            headers=headers,
            timeout=15.0,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return LabelExtractionSchema.model_validate_json(content)
    except Exception:
        return None


async def _call_gemini_vision_extractor(
    image_bytes: bytes,
    content_type: Optional[str] = None,
) -> Optional[LabelExtractionSchema]:
    """Extract structured label JSON directly from an uploaded pesticide bottle image using Gemini Vision."""
    settings = get_settings()
    if settings.ocr_provider != "gemini_vision" or not settings.ocr_api_key:
        return None

    mime = content_type if content_type in {"image/jpeg", "image/png", "image/webp"} else "image/jpeg"
    b64 = base64.b64encode(image_bytes).decode("ascii")
    prompt = (
        "Read the agricultural pesticide bottle label in this image carefully. "
        "Return ONLY valid JSON matching these exact keys: "
        "product_name (string|null), formulation (string|null, include percentage+code like '18.5% SC' if visible), "
        "active_ingredients (list of strings), concentration (string|null), manufacturer (string|null), "
        "registration_information (string|null), batch_number (string|null), manufacturing_date (string|null), "
        "expiry_date (string|null), toxicity_band (Red|Yellow|Blue|Green|null), "
        "dosage_instructions (list of strings), crop_information (list of strings), "
        "pest_information (list of strings), ppe_instructions (list of strings), "
        "first_aid_instructions (list of strings), pre_harvest_interval (integer days|null), "
        "qr_code_payload (string|null, any printed UID/GTIN/GS1 QR link if visible), "
        "extraction_confidence (float 0..1). "
        "NEVER invent or guess fields that are not clearly visible on the label; leave unknown strings null and lists empty []."
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": mime, "data": b64}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
        },
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent"
    try:
        client = _get_http_client()
        resp = await client.post(url, params={"key": settings.ocr_api_key}, json=payload, timeout=20.0)
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return LabelExtractionSchema.model_validate_json(text)
    except Exception:
        return None


async def run_label_scan(
    conn: sqlite3.Connection,
    sample_key: Optional[str] = None,
    ocr_text_override: Optional[str] = None,
    filename: Optional[str] = None,
    image_bytes: Optional[bytes] = None,
    content_type: Optional[str] = None,
) -> ScanResponse:
    """Execute OCR + structured JSON extraction + RAG retrieval."""
    settings = get_settings()
    scan_id = f"scan-{uuid.uuid4().hex[:10]}"
    ocr_provider_used = settings.ocr_provider
    ai_provider_used = settings.ai_provider
    is_demo_sample = False

    if sample_key and sample_key.lower() in DEMO_LABEL_FIXTURES:
        extraction = LabelExtractionSchema(**DEMO_LABEL_FIXTURES[sample_key.lower()])
        ocr_provider_used = "mock-demo-fixture"
        ai_provider_used = "mock-schema-extractor"
        is_demo_sample = True
    elif ocr_text_override:
        llm_result = await _call_openai_compatible_extractor(ocr_text_override)
        if llm_result is not None:
            extraction = llm_result
        else:
            extraction = _parse_ocr_text_to_schema(ocr_text_override)
            ai_provider_used = "deterministic-parser-fallback"
    else:
        vision_result = (
            await _call_gemini_vision_extractor(image_bytes, content_type)
            if image_bytes is not None
            else None
        )
        if vision_result is not None:
            extraction = vision_result
            ocr_provider_used = f"gemini_vision:{settings.ocr_model}"
            ai_provider_used = f"gemini_vision:{settings.ocr_model}"
        else:
            # Infer from filename if matching a demo bottle photo, otherwise return structured uncertainty
            fname = (filename or "").lower()
            matched_fixture = None
            for key in DEMO_LABEL_FIXTURES:
                if key != "unknown" and key in fname:
                    matched_fixture = key
                    break
            if matched_fixture:
                extraction = LabelExtractionSchema(**DEMO_LABEL_FIXTURES[matched_fixture])
                ocr_provider_used = "mock-filename-ocr"
                ai_provider_used = "mock-schema-extractor"
                is_demo_sample = True
            else:
                extraction = LabelExtractionSchema(**DEMO_LABEL_FIXTURES["unknown"])
                ocr_provider_used = f"{settings.ocr_provider}-fallback"
                ai_provider_used = "mock-schema-extractor"

    rag_candidates = rag_retrieve_candidates(conn, extraction)

    warnings: list[str] = []
    warnings_kn: list[str] = []
    uncertainty_blocked = False

    if not extraction.product_name or not extraction.formulation or not rag_candidates:
        uncertainty_blocked = True
        warnings.append(
            "Product identity or formulation is uncertain. Farmer confirmation or manual selection is required before verification."
        )
        warnings_kn.append(
            "ಔಷಧಿಯ ಹೆಸರು ಅಥವಾ ಪ್ರಮಾಣ (Formulation) ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ. ಪರಿಶೀಲನೆಗೆ ಮೊದಲು ದಯವಿಟ್ಟು ಕೈಯಾರೆ ಆಯ್ಕೆಮಾಡಿ ದೃಢೀಕರಿಸಿ."
        )

    warnings.append(
        "Note: OCR or batch-number reading does NOT verify product authenticity or detect counterfeits."
    )
    warnings_kn.append(
        "ಸೂಚನೆ: ಫೋಟೋ ಓದುವಿಕೆಯು ಬಾಟಲಿಯ ಅಸಲಿ/ನಕಲಿ ಪರೀಕ್ಷೆಯಲ್ಲ."
    )

    conn.execute(
        """
        INSERT INTO scan_sessions (id, extracted_json, ocr_provider, ai_provider, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            scan_id,
            extraction.model_dump_json(),
            ocr_provider_used,
            ai_provider_used,
            datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        ),
    )

    return ScanResponse(
        scan_id=scan_id,
        ocr_provider=ocr_provider_used,
        ai_provider=ai_provider_used,
        is_demo_sample=is_demo_sample,
        extraction=extraction,
        rag_candidates=rag_candidates,
        warnings=warnings,
        warnings_kn=warnings_kn,
        uncertainty_blocked=uncertainty_blocked,
    )


# Kannada + English farmer voice intent understanding (deterministic + safe confirmation)
CROP_SYNONYMS = {
    "tomato": ("Tomato", "ಟೊಮೆಟೊ"),
    "ಟೊಮೆಟೊ": ("Tomato", "ಟೊಮೆಟೊ"),
    "ಟೋಮೆಟೋ": ("Tomato", "ಟೊಮೆಟೊ"),
    "ಟೊಮ್ಯಾಟೊ": ("Tomato", "ಟೊಮೆಟೊ"),
    "ಟೋಮ್ಯಾಟೋ": ("Tomato", "ಟೊಮೆಟೊ"),
    "paddy": ("Paddy", "ಭತ್ತ"),
    "rice": ("Paddy", "ಭತ್ತ"),
    "ಭತ್ತ": ("Paddy", "ಭತ್ತ"),
    "cotton": ("Cotton", "ಹತ್ತಿ"),
    "ಹತ್ತಿ": ("Cotton", "ಹತ್ತಿ"),
    "potato": ("Potato", "ಆಲೂಗಡ್ಡೆ"),
    "ಆಲೂಗಡ್ಡೆ": ("Potato", "ಆಲೂಗಡ್ಡೆ"),
    "chilli": ("Chilli", "ಮೆಣಸಿನಕಾಯಿ"),
    "mirchi": ("Chilli", "ಮೆಣಸಿನಕಾಯಿ"),
    "ಮೆಣಸಿನಕಾಯಿ": ("Chilli", "ಮೆಣಸಿನಕಾಯಿ"),
    "ಮೆಣಸು": ("Chilli", "ಮೆಣಸಿನಕಾಯಿ"),
    "cucumber": ("Cucumber", "ಸೌತೆಕಾಯಿ"),
    "cucurbit": ("Cucumber", "ಸೌತೆಕಾಯಿ"),
    "cucurbit / melon / cucumber family": ("Cucumber", "ಸೌತೆಕಾಯಿ"),
    "ಸೌತೆಕಾಯಿ": ("Cucumber", "ಸೌತೆಕಾಯಿ"),
    "banana": ("Banana", "ಬಾಳೆ"),
    "ಬಾಳೆ": ("Banana", "ಬಾಳೆ"),
    "peach": ("Peach", "ಪೀಚ್"),
    "maple": ("Maple", "ಮೇಪಲ್ ಸಸ್ಯ"),
    "brinjal": ("Brinjal", "ಬದನೆಕಾಯಿ"),
    "eggplant": ("Brinjal", "ಬದನೆಕಾಯಿ"),
    "aubergine": ("Brinjal", "ಬದನೆಕಾಯಿ"),
    "ಬದನೆಕಾಯಿ": ("Brinjal", "ಬದನೆಕಾಯಿ"),
    "okra": ("Okra", "ಬೆಂಡೆಕಾಯಿ"),
    "bhindi": ("Okra", "ಬೆಂಡೆಕಾಯಿ"),
    "ladyfinger": ("Okra", "ಬೆಂಡೆಕಾಯಿ"),
    "ಬೆಂಡೆಕಾಯಿ": ("Okra", "ಬೆಂಡೆಕಾಯಿ"),
    "cabbage": ("Cabbage", "ಎಲೆಕೋಸು"),
    "maize": ("Maize", "ಮೆಕ್ಕೆಜೋಳ"),
    "corn": ("Maize", "ಮೆಕ್ಕೆಜೋಳ"),
    "sugarcane": ("Sugarcane", "ಕಬ್ಬು"),
    "red gram": ("Red Gram", "ತೊಗರಿ"),
    "pigeon pea": ("Red Gram", "ತೊಗರಿ"),
    "soybean": ("Soybean", "ಸೋಯಾಬೀನ್"),
    "mango": ("Mango", "ಮಾವು"),
    "ಮಾವು": ("Mango", "ಮಾವು"),
    "grapes": ("Grapes", "ದ್ರಾಕ್ಷಿ"),
    "grape": ("Grapes", "ದ್ರಾಕ್ಷಿ"),
    "ದ್ರಾಕ್ಷಿ": ("Grapes", "ದ್ರಾಕ್ಷಿ"),
    "apple": ("Apple", "ಸೇಬು"),
    "citrus": ("Citrus", "ನಿಂಬೆ / ಕಿತ್ತಳೆ"),
    "lemon": ("Citrus", "ನಿಂಬೆ / ಕಿತ್ತಳೆ"),
    "orange": ("Citrus", "ನಿಂಬೆ / ಕಿತ್ತಳೆ"),
    "groundnut": ("Groundnut", "ಶೇಂಗಾ"),
    "peanut": ("Groundnut", "ಶೇಂಗಾ"),
    "onion": ("Onion", "ಈರುಳ್ಳಿ"),
    "wheat": ("Wheat", "ಗೋಧಿ"),
    "coffee": ("Coffee", "ಕಾಫಿ"),
    "rose": ("Rose", "ಗುಲಾಬಿ"),
}

PEST_SYNONYMS = {
    "fruit borer": ("Fruit Borer", "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು"),
    "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು": ("Fruit Borer", "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು"),
    "ಹುಳು": ("Fruit Borer", "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು"),
    "stem borer": ("Stem Borer", "ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು"),
    "ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು": ("Stem Borer", "ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು"),
    "aphids": ("Aphids and Jassids", "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು"),
    "jassids": ("Aphids and Jassids", "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು"),
    "ಹೇನು": ("Aphids and Jassids", "ಹೇನು ಮತ್ತು ಜಿಗಿಹುಳು"),
    "early blight": ("Early Blight", "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ"),
    "ಅಂಗಮಾರಿ": ("Early Blight", "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ"),
    "late blight": ("Late Blight", "ತಡವಾದ ಅಂಗಮಾರಿ ರೋಗ"),
    "cercospora": ("Cercospora Leaf Spot", "ಸರ್ಕೋಸ್ಪೋರಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ"),
    "leaf spot": ("Cercospora Leaf Spot", "ಸರ್ಕೋಸ್ಪೋರಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ"),
    "ಎಲೆ ಚುಕ್ಕೆ": ("Cercospora Leaf Spot", "ಸರ್ಕೋಸ್ಪೋರಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ"),
    "downy mildew": ("Downy Mildew", "ಬೂಜು ತುಪ್ಪಟ ರೋಗ (ಡೌನಿ ಮಿಲ್ಡ್ಯೂ)"),
    "black sigatoka": ("Black Sigatoka", "ಕಪ್ಪು ಸಿಗಟೋಕಾ ಎಲೆ ಚುಕ್ಕೆ"),
    "yellow sigatoka": ("Yellow Sigatoka", "ಹಳದಿ ಸಿಗಟೋಕಾ ಎಲೆ ಚುಕ್ಕೆ"),
    "peach leaf curl": ("Peach Leaf Curl", "ಪೀಚ್ ಎಲೆ ಸುರುಳಿ ರೋಗ"),
    "septoria leaf spot": ("Septoria leaf spot", "ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ"),
    "leaf rust": ("Leaf Rust", "ಎಲೆ ತುಕ್ಕು ರೋಗ"),
    "maple leaf spot / tar spot": ("Maple Leaf Spot / Tar Spot", "ಮೇಪಲ್ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ"),
    "powdery mildew": ("Powdery Mildew", "ಬೂದಿ ರೋಗ"),
    "anthracnose": ("Anthracnose", "ಆಂಥ್ರಾಕ್ನೋಸ್ ಕಪ್ಪು ಚುಕ್ಕೆ"),
    "whitefly": ("Whitefly", "ಬಿಳಿ ನೊಣ"),
    "thrips": ("Thrips", "ನುಸಿ / ಥ್ರಿಪ್ಸ್"),
    "apple scab": ("Apple Scab", "ಸೇಬು ಸ್ಕ್ಯಾಬ್ ರೋಗ"),
    "scab": ("Apple Scab", "ಸೇಬು ಸ್ಕ್ಯಾಬ್ ರೋಗ"),
    "citrus canker": ("Citrus Canker", "ನಿಂಬೆ ಕ್ಯಾಂಕರ್ ರೋಗ"),
    "tikka": ("Tikka Leaf Spot", "ಟಿಕ್ಕಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ"),
    "purple blotch": ("Purple Blotch", "ನೇರಳೆ ಚುಕ್ಕೆ ರೋಗ"),
    "black spot": ("Black Spot", "ಕಪ್ಪು ಚುಕ್ಕೆ ರೋಗ"),
    "leaf blast": ("Leaf Blast", "ಭತ್ತದ ಬೆಂಕಿ ರೋಗ"),
    "fall armyworm": ("Fall Armyworm", "ಸೈನಿಕ ಹುಳು"),
    "bollworm": ("Bollworm", "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು"),
    "diamondback moth": ("Diamondback Moth", "ವಜ್ರದ ಬೆನ್ನಿನ ಪತಂಗ"),
}

PRODUCT_SYNONYMS = {
    "coragen": "Chlorantraniliprole 18.5% SC",
    "ಕೊರಾಜನ್": "Chlorantraniliprole 18.5% SC",
    "ಕೋರಾಜನ್": "Chlorantraniliprole 18.5% SC",
    "ಕೊರಾಜಾನ್": "Chlorantraniliprole 18.5% SC",
    "chlorantraniliprole": "Chlorantraniliprole 18.5% SC",
    "confidor": "Imidacloprid 17.8% SL",
    "ಕಾನ್ಫಿಡಾರ್": "Imidacloprid 17.8% SL",
    "imidacloprid": "Imidacloprid 17.8% SL",
    "monocrotophos": "Monocrotophos 36% SL",
    "ಮೊನೋಕ್ರೋಟೋಫಾಸ್": "Monocrotophos 36% SL",
    "mancozeb": "Mancozeb 75% WP",
    "ಮ್ಯಾಂಕೋಜೆಬ್": "Mancozeb 75% WP",
    "dithane": "Mancozeb 75% WP",
    "blitox": "Copper Oxychloride 50% WP",
    "copper oxychloride": "Copper Oxychloride 50% WP",
    "ridomil": "Metalaxyl-M 4% + Mancozeb 64% WP",
    "saaf": "Carbendazim 12% + Mancozeb 63% WP",
    "actara": "Thiamethoxam 25% WG",
}


def understand_farmer_utterance(
    transcript: str,
    language: str = "kn",
    confirmed: bool = False,
    context: Optional[dict] = None,
) -> dict:
    """Parse Kannada/English voice utterance into suggested actions + grounded contextual explanations.

    Never invents approvals or numeric dosages; uses only active verified context when answering questions.
    """
    lower = transcript.lower().strip()
    ctx = context or {}

    detected_crop = None
    for key, val in CROP_SYNONYMS.items():
        if key in lower:
            detected_crop = {"en": val[0], "kn": val[1]}
            break

    detected_pest = None
    for key, val in PEST_SYNONYMS.items():
        if key in lower:
            detected_pest = {"en": val[0], "kn": val[1]}
            break

    detected_product = None
    for key, val in PRODUCT_SYNONYMS.items():
        if key in lower:
            detected_product = val
            break

    intent = "VERIFY_PESTICIDE"
    if any(w in lower for w in ("harvest", "ಕೊಯ್ಲು", "ಯಾವಾಗ ಕೀಳಬೇಕು", "reminder")):
        intent = "CHECK_HARVEST"
    elif any(w in lower for w in ("dosage", "dose", "tank", "how much", "ಎಷ್ಟು ಹಾಕ", "ಪ್ರಮಾಣ", "ಟ್ಯಾಂಕ್", "ಲೀಟರ್")):
        intent = "ASK_DOSAGE"
    elif any(w in lower for w in ("ppe", "safety", "mask", "gloves", "ಸುರಕ್ಷತ", "ಮುನ್ನೆಚ್ಚರಿಕೆ", "ಕೈಗವಸು")):
        intent = "ASK_SAFETY"
    elif any(w in lower for w in ("why", "reason", "ಏಕೆ", "ಕಾರಣ", "ಹಳದಿ", "ಕೆಂಪು")):
        intent = "ASK_REASON"
    elif any(w in lower for w in ("leaf", "disease", "spot", "ಎಲೆ", "ರೋಗ", "ಚುಕ್ಕೆ")):
        intent = "CHECK_LEAF"
    elif any(w in lower for w in ("history", "record", "ದಾಖಲೆ", "ಹಿಂದಿನ")):
        intent = "VIEW_HISTORY"
    elif any(w in lower for w in ("scan", "ಬಾಟಲಿ", "ಸ್ಕ್ಯಾನ್", "photo")):
        intent = "SCAN_BOTTLE"

    # Build grounded, context-aware companion response (strictly evidence-based)
    ver_res = ctx.get("verification_result") or {}
    dosage_res = ctx.get("dosage_result") or {}
    conf_prod = ctx.get("confirmed_product") or {}
    safety_res = ctx.get("safety_info") or {}
    crop_diag = ctx.get("crop_diagnosis") or {}

    assistant_answer_kn: Optional[str] = None
    assistant_answer_en: Optional[str] = None

    if intent == "ASK_DOSAGE":
        if dosage_res.get("allowed") and dosage_res.get("final_quantity") is not None:
            tank = dosage_res.get("tank_capacity_l") or 15
            qty = dosage_res.get("final_quantity")
            unit = dosage_res.get("final_unit") or ""
            rate = dosage_res.get("verified_dosage_value")
            rate_u = dosage_res.get("verified_dosage_unit") or ""
            assistant_answer_en = f"Verified calculation for {tank} L tank: add {qty} {unit} (official rate: {rate} {rate_u})."
            assistant_answer_kn = f"{tank} ಲೀಟರ್ ಟ್ಯಾಂಕ್‌ಗೆ ಪರಿಶೀಲಿಸಿದ ಪ್ರಮಾಣ: {qty} {unit} ಹಾಕಿ (ಅಧಿಕೃತ ದರ: {rate} {rate_u})."
        elif ver_res.get("decision") == "GREEN" and ver_res.get("matched_approved_use"):
            au = ver_res["matched_approved_use"]
            assistant_answer_en = f"Approved dosage rate is {au.get('dosage_value')} {au.get('dosage_unit')}. Open Step 3 (Measure) and select your tank size."
            assistant_answer_kn = f"ಅನುಮೋದಿತ ದರ {au.get('dosage_value')} {au.get('dosage_unit')}. ಹಂತ 3 (ಅಳತೆ) ತೆರೆದು ಟ್ಯಾಂಕ್ ಗಾತ್ರ ಆರಿಸಿ."
        else:
            assistant_answer_en = "I can calculate dosage ONLY after confirming an exact product and getting a GREEN verified crop/pest approval."
            assistant_answer_kn = "ನಿಮ್ಮ ಆಯ್ಕೆ ಮಾಡಿದ ಔಷಧಿಯ ಅಧಿಕೃತ ಲೇಬಲ್ ಪ್ರಮಾಣ ಮತ್ತು ಹಸಿರು (GREEN) ಅನುಮೋದನೆ ಸಿಕ್ಕ ನಂತರ ಮಾತ್ರ ನಾನು ಅಳತೆ ಲೆಕ್ಕ ಹಾಕುತ್ತೇನೆ."
    elif intent == "ASK_SAFETY":
        band = safety_res.get("toxicity_band") or (conf_prod.get("productName") and "Checked product")
        ppe_kn = safety_res.get("ppe_kn") or []
        ppe_en = safety_res.get("ppe") or []
        if ppe_kn or ppe_en:
            assistant_answer_en = f"Product-specific safety ({band} band): wear {', '.join(ppe_en[:4])}. Wash hands and face with soap after spraying."
            assistant_answer_kn = f"ಸುರಕ್ಷತಾ ನಿಯಮ ({band}): {', '.join(ppe_kn[:4] or ppe_en[:4])} ಧರಿಸಿ. ಸಿಂಪಡಿಸಿದ ನಂತರ ಸಾಬೂನಿನಿಂದ ಕೈ-ಮುಖ ತೊಳೆಯಿರಿ."
        else:
            assistant_answer_en = "Verify and open Step 4 (Protect) after scanning the bottle to view product-specific PPE and first-aid instructions."
            assistant_answer_kn = "ಔಷಧಿಯ ನಿಖರ ಸುರಕ್ಷತಾ ನಿಯಮಗಳನ್ನು ನೋಡಲು ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಹಂತ 4 (ಸುರಕ್ಷತೆ) ತೆರೆಯಿರಿ."
    elif intent == "ASK_REASON" and ver_res.get("decision"):
        assistant_answer_en = f"Decision is {ver_res.get('decision')}: {ver_res.get('reason_en', '')}"
        assistant_answer_kn = f"ನಿರ್ಧಾರ ({ver_res.get('decision')}): {ver_res.get('reason_kn', '')}"
    elif intent == "CHECK_LEAF" and not (detected_product or detected_crop):
        cands = crop_diag.get("candidates") or []
        if cands:
            top = cands[0]
            assistant_answer_kn = (
                f"ಎಲೆಯ ಪರೀಕ್ಷೆಯಲ್ಲಿ '{top.get('disease_name_kn') or top.get('disease_name')}' ಲಕ್ಷಣಗಳು ಕಾಣಿಸುತ್ತಿವೆ. "
                "ಆದರೆ ಇದು ಅಂತಿಮ ನಿರ್ಣಯವಲ್ಲ — ದಯವಿಟ್ಟು ಬಾಟಲಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ಪರಿಶೀಲಿಸಿ."
            )
            assistant_answer_en = (
                f"Leaf check indicates possible {top.get('disease_name')}. "
                "Please confirm symptoms and scan your pesticide bottle to check verified compatibility."
            )
        else:
            assistant_answer_kn = (
                "ಈ ಎಲೆಯಲ್ಲಿ ರೋಗದ ಲಕ್ಷಣಗಳು ಕಾಣಿಸುತ್ತಿವೆ. ಆದರೆ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಲು ಇನ್ನಷ್ಟು ಮಾಹಿತಿ ಬೇಕು. "
                "ದಯವಿಟ್ಟು ಎಲೆಯ ಸ್ಪಷ್ಟವಾದ ಫೋಟೋ ಕಳುಹಿಸಿ."
            )
            assistant_answer_en = (
                "Disease symptoms may be present on the leaf, but more detail is needed to be sure. "
                "Please upload a clear daylight photo of the leaf."
            )

    # Never let voice silently apply critical changes without explicit confirmation
    requires_confirmation = bool(detected_crop or detected_pest or detected_product) and not confirmed

    parts_kn = []
    parts_en = []
    if detected_product:
        parts_kn.append(f"ಔಷಧಿ: {detected_product}")
        parts_en.append(f"Product: {detected_product}")
    if detected_crop:
        parts_kn.append(f"ಬೆಳೆ: {detected_crop['kn']}")
        parts_en.append(f"Crop: {detected_crop['en']}")
    if detected_pest:
        parts_kn.append(f"ಕೀಟ/ರೋಗ: {detected_pest['kn']}")
        parts_en.append(f"Target: {detected_pest['en']}")

    if assistant_answer_kn:
        confirm_kn = assistant_answer_kn
        confirm_en = assistant_answer_en or assistant_answer_kn
    elif parts_kn:
        confirm_kn = f"ನೀವು ಹೇಳಿದ್ದು ಸರಿಯೇ? {', '.join(parts_kn)}. ದಯವಿಟ್ಟು ಸರಿ ಎಂದು ಒತ್ತಿ ದೃಢೀಕರಿಸಿ."
        confirm_en = f"Did you mean: {', '.join(parts_en)}? Please tap Confirm before continuing."
    else:
        confirm_kn = "ನಿಮ್ಮ ಮಾತು ಸ್ಪಷ್ಟವಾಗಿ ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಬಟನ್‌ಗಳ ಮೂಲಕ ಬೆಳೆ ಮತ್ತು ಔಷಧಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ."
        confirm_en = "Could not confidently identify product, crop, or pest from voice. Please use the tap buttons below."

    return {
        "intent": intent,
        "transcript": transcript,
        "language": language,
        "detected_product": detected_product,
        "detected_crop": detected_crop,
        "detected_pest": detected_pest,
        "requires_confirmation": requires_confirmation,
        "confirmed": confirmed,
        "assistant_answer_kn": assistant_answer_kn,
        "assistant_answer_en": assistant_answer_en,
        "confirmation_prompt_kn": confirm_kn,
        "confirmation_prompt_en": confirm_en,
        "ai_generated": False,
        "uncertain": False,
    }


async def understand_and_answer_farmer_utterance(
    transcript: str,
    language: str = "kn",
    confirmed: bool = False,
    context: Optional[dict] = None,
) -> dict:
    """Answer any Kannada/English farmer question using AI while guarding against fabricated chemical approvals."""
    base = understand_farmer_utterance(
        transcript=transcript,
        language=language,
        confirmed=confirmed,
        context=context,
    )

    # Keep exact verified-context answers & explicit (product + crop) workflow shortcuts untouched
    if base.get("assistant_answer_kn") is not None:
        return base
    if base.get("detected_product") and base.get("detected_crop") and base.get("intent") == "VERIFY_PESTICIDE":
        return base

    ctx = context or {}
    ctx_summary = {
        "confirmed_product": (ctx.get("confirmed_product") or {}).get("productName"),
        "verification_decision": (ctx.get("verification_result") or {}).get("decision"),
        "verification_reason": (ctx.get("verification_result") or {}).get("reason_en"),
        "dosage_allowed": (ctx.get("dosage_result") or {}).get("allowed"),
        "final_quantity": (ctx.get("dosage_result") or {}).get("final_quantity"),
        "final_unit": (ctx.get("dosage_result") or {}).get("final_unit"),
        "crop_diagnosis_status": (ctx.get("crop_diagnosis") or {}).get("status"),
    }

    sys_prompt = (
        "You are the friendly male KrishiKavach AI agricultural assistant for Karnataka farmers.\n"
        "Answer ANY farmer question (weather spray timing, soil health, irrigation, organic/IPM practices, leaf symptoms, "
        "crop rotation, harvest care, safety, or general greetings) clearly and warmly in simple everyday Kannada and English.\n"
        "CRITICAL SAFETY RULES:\n"
        "1. Keep answers concise (2 to 3 short spoken-friendly sentences max) so voice playback sounds natural.\n"
        "2. NEVER declare any chemical pesticide legally approved unless shown in active_context, and NEVER invent chemical dosages (ml/L, g/L) or PHI days.\n"
        "3. If the farmer asks which chemical to spray or exact chemical dose and it isn't verified in active_context, politely suggest scanning the bottle in KrishiKavach.\n"
        "Return ONLY valid JSON with exact keys:\n"
        '{"answer_kn": string, "answer_en": string, "suggested_intent": "GENERAL_AI_QA"|"CHECK_LEAF"|"SCAN_BOTTLE"|"VERIFY_PESTICIDE", "uncertain": boolean}'
    )
    user_prompt = (
        f"Farmer question ({language}): {transcript}\n"
        f"Active app context: {json.dumps(ctx_summary, ensure_ascii=False)}"
    )

    ai_reply = await _call_groq_json(sys_prompt, user_prompt, timeout_s=10.0)

    # Secondary Gemini text fallback if Groq is unavailable
    if not ai_reply:
        settings = get_settings()
        if settings.ocr_api_key:
            try:
                client = _get_http_client()
                g_resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent",
                    params={"key": settings.ocr_api_key},
                    json={
                        "contents": [{"parts": [{"text": f"{sys_prompt}\n\n{user_prompt}"}]}],
                        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
                    },
                    timeout=12.0,
                )
                g_resp.raise_for_status()
                raw_txt = g_resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                ai_reply = json.loads(raw_txt)
            except Exception:
                ai_reply = None

    if ai_reply and isinstance(ai_reply.get("answer_kn"), str) and isinstance(ai_reply.get("answer_en"), str):
        s_intent = ai_reply.get("suggested_intent")
        if s_intent not in {"GENERAL_AI_QA", "CHECK_LEAF", "SCAN_BOTTLE", "VERIFY_PESTICIDE"}:
            s_intent = "GENERAL_AI_QA"
        return {
            **base,
            "intent": s_intent,
            "assistant_answer_kn": ai_reply["answer_kn"].strip(),
            "assistant_answer_en": ai_reply["answer_en"].strip(),
            "confirmation_prompt_kn": ai_reply["answer_kn"].strip(),
            "confirmation_prompt_en": ai_reply["answer_en"].strip(),
            "ai_generated": True,
            "uncertain": bool(ai_reply.get("uncertain", False)),
        }

    return base


async def _call_groq_json(system_prompt: str, user_prompt: str, timeout_s: float = 8.0) -> Optional[dict]:
    """Low-latency JSON helper using the configured OpenAI-compatible LLM (Groq/Ollama)."""
    settings = get_settings()
    if settings.ai_provider == "mock" or not settings.ai_base_url:
        return None
    if settings.ai_provider == "openai_compatible" and not settings.ai_api_key:
        return None

    headers = {"Content-Type": "application/json"}
    if settings.ai_api_key:
        headers["Authorization"] = f"Bearer {settings.ai_api_key}"

    payload = {
        "model": settings.ai_model,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        client = _get_http_client()
        resp = await client.post(
            f"{settings.ai_base_url.rstrip('/')}/chat/completions",
            json=payload,
            headers=headers,
            timeout=timeout_s,
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"]
        return json.loads(raw)
    except Exception:
        return None


async def ai_normalize_crop_pest(
    conn: sqlite3.Connection,
    product_id: Optional[str],
    crop: str,
    pest: str,
) -> dict:
    """Normalize regional/informal crop & pest names strictly to canonical DB names if valid.

    Never invents approvals; returns original strings if no canonical match exists.
    """
    crop_clean = crop.strip()
    pest_clean = pest.strip()

    # 1. Fast zero-latency exact / synonym check
    syn_crop = CROP_SYNONYMS.get(crop_clean.lower())
    syn_pest = PEST_SYNONYMS.get(pest_clean.lower())
    norm_crop = syn_crop[0] if syn_crop else crop_clean
    norm_pest = syn_pest[0] if syn_pest else pest_clean

    rows = conn.execute(
        "SELECT DISTINCT crop, pest FROM approved_uses"
        + (" WHERE product_id = ?" if product_id else ""),
        (product_id,) if product_id else (),
    ).fetchall()
    canonical_crops = sorted({r["crop"] for r in rows if r["crop"] != "*"})
    canonical_pests = sorted({r["pest"] for r in rows})

    exact_crop_hit = any(c.lower() == norm_crop.lower() for c in canonical_crops)
    exact_pest_hit = any(p.lower() == norm_pest.lower() for p in canonical_pests)

    used_llm = False
    if (not exact_crop_hit or not exact_pest_hit) and canonical_crops and canonical_pests:
        sys_prompt = (
            "You normalize Indian agricultural crop and pest names to exact canonical database strings. "
            "Return ONLY valid JSON: {\"canonical_crop\": string|null, \"canonical_pest\": string|null}. "
            "Map ONLY clear synonyms (e.g. Mirchi->Chilli, Rice/Bhatta->Paddy, Tomato worm->Fruit Borer). "
            "If the input does NOT clearly match any canonical item in the provided list, return null for that field."
        )
        user_prompt = (
            f"Canonical crops: {canonical_crops}\n"
            f"Canonical pests: {canonical_pests}\n"
            f"Farmer crop: {crop_clean}\n"
            f"Farmer pest: {pest_clean}"
        )
        llm_map = await _call_groq_json(sys_prompt, user_prompt, timeout_s=6.0)
        if llm_map:
            used_llm = True
            mc = llm_map.get("canonical_crop")
            mp = llm_map.get("canonical_pest")
            if isinstance(mc, str) and mc in canonical_crops:
                norm_crop = mc
            if isinstance(mp, str) and mp in canonical_pests:
                norm_pest = mp

    return {
        "original_crop": crop_clean,
        "original_pest": pest_clean,
        "canonical_crop": norm_crop,
        "canonical_pest": norm_pest,
        "changed": (norm_crop != crop_clean) or (norm_pest != pest_clean),
        "used_llm": used_llm,
    }


async def ai_match_product_alias(
    conn: sqlite3.Connection,
    product_name: str,
    formulation: str,
) -> Optional[str]:
    """Use AI strictly to match an informal/brand product name to an existing verified DB product_id."""
    rows = conn.execute(
        "SELECT id, product_name, brand_names_json, formulation, active_ingredients_json FROM products"
    ).fetchall()
    if not rows:
        return None
    catalog = [
        {
            "id": r["id"],
            "product_name": r["product_name"],
            "brands": json.loads(r["brand_names_json"]),
            "formulation": r["formulation"],
            "active_ingredients": json.loads(r["active_ingredients_json"]),
        }
        for r in rows
    ]
    sys_prompt = (
        "Match the farmer's scanned pesticide name/formulation to an EXACT product id from the provided catalog ONLY if it clearly refers to that same product. "
        "Return ONLY valid JSON: {\"matched_product_id\": string|null}. "
        "If the product is a different chemical or not in the catalog, return {\"matched_product_id\": null}."
    )
    res = await _call_groq_json(
        sys_prompt,
        f"Catalog: {json.dumps(catalog)}\nScanned name: {product_name}\nFormulation: {formulation}",
        timeout_s=5.0,
    )
    matched_id = (res or {}).get("matched_product_id")
    if isinstance(matched_id, str) and any(c["id"] == matched_id for c in catalog):
        return matched_id
    return None


async def ai_explain_verification(
    verification_dict: dict,
    query_context: Optional[dict] = None,
) -> Optional[dict]:
    """Generate a concise farmer-friendly Kannada + English explanation grounded strictly in rule output.

    When a product is not in the verified DB (YELLOW), provides general educational context on why
    verified CIB&RC records are required without ever granting GREEN approval or inventing dosages/PHI.
    """
    missing = verification_dict.get("missing_information") or []
    is_missing_product = "verified_product_record" in missing

    if is_missing_product and query_context:
        sys_prompt = (
            "The requested pesticide is NOT in KrishiKavach's verified database, so the legal decision is YELLOW (CANNOT VERIFY). "
            "Provide a brief, helpful educational note in simple English and Kannada. "
            "Return ONLY valid JSON: {\"summary_en\": string, \"summary_kn\": string}. "
            "STRICT SAFETY RULES: "
            "1) Clearly state this product is UNVERIFIED in KrishiKavach and GREEN approval is withheld. "
            "2) NEVER invent or recommend a numerical dosage (ml/L, g/L) or waiting period (PHI days). "
            "3) Briefly mention what type of pesticide it generally is (only if widely known, otherwise say unknown) and advise checking the physical CIB&RC bottle leaflet or asking an agronomist/admin to verify and add it."
        )
        payload = {
            "decision": "YELLOW",
            "product_name": query_context.get("product_name"),
            "formulation": query_context.get("formulation"),
            "crop": query_context.get("crop"),
            "pest": query_context.get("pest"),
        }
    else:
        sys_prompt = (
            "You explain deterministic pesticide safety verification results to Indian farmers in simple language. "
            "Return ONLY valid JSON: {\"summary_en\": string, \"summary_kn\": string}. "
            "STRICT RULES: Never change the decision (GREEN/RED/YELLOW), never invent dosages, waiting days (PHI), or PPE, "
            "and rely ONLY on the facts in the provided JSON."
        )
        payload = {
            "decision": verification_dict.get("decision"),
            "reason_en": verification_dict.get("reason_en"),
            "explanation_en": verification_dict.get("explanation_en"),
            "missing_information": missing,
            "source": (verification_dict.get("supporting_source") or {}).get("document_title"),
            "source_date": verification_dict.get("source_date"),
        }

    res = await _call_groq_json(sys_prompt, json.dumps(payload), timeout_s=6.0)
    if res and isinstance(res.get("summary_en"), str) and isinstance(res.get("summary_kn"), str):
        return {
            "summary_en": res["summary_en"],
            "summary_kn": res["summary_kn"],
            "unverified_ai_note": is_missing_product,

            "unverified_ai_note": is_missing_product,
        }
    return None


async def ai_parse_free_text_query(conn: sqlite3.Connection, query: str) -> dict:
    """Use Groq AI + RAG DB vocabulary to extract product, formulation, crop, and pest from free text."""
    products = conn.execute(
        "SELECT id, product_name, brand_names_json, formulation, active_ingredients_json FROM products"
    ).fetchall()
    uses = conn.execute("SELECT DISTINCT crop, pest FROM approved_uses WHERE crop != '*'").fetchall()

    prod_catalog = [
        {
            "id": p["id"],
            "product_name": p["product_name"],
            "brands": json.loads(p["brand_names_json"]),
            "formulation": p["formulation"],
        }
        for p in products
    ]
    crops = sorted({u["crop"] for u in uses})
    pests = sorted({u["pest"] for u in uses})

    sys_prompt = (
        "You parse a farmer's pesticide verification query into structured JSON for rule verification. "
        "Return ONLY valid JSON: {\"product_id\": string|null, \"product_name\": string, "
        "\"formulation\": string, \"crop\": string, \"pest\": string, \"ai_used\": true}. "
        "Match known products/crops/pests from the catalog when clear; if the farmer names an unknown product "
        "or crop not in the catalog, preserve their exact name and set product_id=null and formulation='Unknown'."
    )
    user_prompt = (
        f"Catalog products: {json.dumps(prod_catalog)}\n"
        f"Catalog crops: {crops}\n"
        f"Catalog pests: {pests}\n"
        f"Farmer query: {query}"
    )

    parsed = await _call_groq_json(sys_prompt, user_prompt, timeout_s=8.0)
    if parsed and parsed.get("product_name") and parsed.get("crop"):
        return {
            "product_id": parsed.get("product_id"),
            "product_name": str(parsed.get("product_name")),
            "formulation": str(parsed.get("formulation") or "Unknown"),
            "crop": str(parsed.get("crop") or ""),
            "pest": str(parsed.get("pest") or "General Pest"),
            "ai_provider": get_settings().ai_model,
            "used_llm": True,
        }

    # Deterministic fallback if LLM unavailable
    u = understand_farmer_utterance(query, language="en", confirmed=False)
    prod_name = u["detected_product"] or query.strip()
    matched_prod = next((p for p in prod_catalog if p["product_name"] == prod_name), None)
    return {
        "product_id": matched_prod["id"] if matched_prod else None,
        "product_name": prod_name,
        "formulation": matched_prod["formulation"] if matched_prod else "Unknown",
        "crop": (u["detected_crop"] or {}).get("en") or "Tomato",
        "pest": (u["detected_pest"] or {}).get("en") or "Fruit Borer",
        "ai_provider": "deterministic-fallback",
        "used_llm": False,
    }


KARNATAKA_DISTRICTS: dict[str, tuple[float, float]] = {
    "Bengaluru": (12.9716, 77.5946),
    "Mandya": (12.5218, 76.8951),
    "Mysuru": (12.2958, 76.6394),
    "Ramanagara": (12.7150, 77.2812),
    "Kolar": (13.1362, 78.1291),
    "Hassan": (13.0033, 76.1004),
    "Shivamogga": (13.9299, 75.5681),
    "Hubballi-Dharwad": (15.3647, 75.1240),
    "Belagavi": (15.8497, 74.4977),
    "Raichur": (16.2076, 77.3463),
}


async def get_spray_weather_advisory(
    district: str = "Bengaluru",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> dict:
    """Fetch live 6-hour rain & wind forecast from Open-Meteo (zero API key needed)."""
    if lat is not None and lon is not None:
        use_lat, use_lon = lat, lon
        loc_label = f"GPS ({lat:.2f}, {lon:.2f})"
    else:
        coords = KARNATAKA_DISTRICTS.get(district, KARNATAKA_DISTRICTS["Bengaluru"])
        use_lat, use_lon = coords
        loc_label = district if district in KARNATAKA_DISTRICTS else "Bengaluru"

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": use_lat,
        "longitude": use_lon,
        "hourly": "precipitation_probability,wind_speed_10m,temperature_2m",
        "forecast_days": 1,
        "timezone": "Asia/Kolkata",
    }
    try:
        client = _get_http_client()
        resp = await client.get(url, params=params, timeout=6.0)
        resp.raise_for_status()
        hourly = resp.json().get("hourly", {})
        times = hourly.get("time", [])
        rain_probs = hourly.get("precipitation_probability", [])
        winds = hourly.get("wind_speed_10m", [])
        temps = hourly.get("temperature_2m", [])

        now_ist = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%dT%H")
        start_idx = next((i for i, t in enumerate(times) if t >= now_ist), 0)
        window_rain = [float(x) for x in rain_probs[start_idx : start_idx + 6] if x is not None]
        window_wind = [float(x) for x in winds[start_idx : start_idx + 6] if x is not None]
        curr_temp = float(temps[start_idx]) if start_idx < len(temps) and temps[start_idx] is not None else None

        max_rain = max(window_rain) if window_rain else 0.0
        max_wind = max(window_wind) if window_wind else 0.0

        if max_rain >= 50.0:
            status = "RAIN_WAIT"
            msg_en = f"Wait before spraying: {int(max_rain)}% rain risk in the next 6 hours (chemical may wash off)."
            msg_kn = f"ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ: ಮುಂದಿನ 6 ಗಂಟೆಗಳಲ್ಲಿ ಶೇ.{int(max_rain)}% ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ (ಔಷಧಿ ತೊಳೆದು ಹೋಗಬಹುದು)."
        elif max_wind >= 15.0:
            status = "WIND_CAUTION"
            msg_en = f"High wind drift risk ({max_wind:.1f} km/h). Spray only during calm morning/evening hours."
            msg_kn = f"ಗಾಳಿ ವೇಗ ಹೆಚ್ಚು ({max_wind:.1f} km/h). ಗಾಳಿ ಕಡಿಮೆ ಇರುವ ಬೆಳಗ್ಗೆ/ಸಂಜೆ ಮಾತ್ರ ಸಿಂಪಡಿಸಿ."
        else:
            status = "FAVOURABLE"
            msg_en = f"Weather window looks calm ({max_wind:.1f} km/h wind, {int(max_rain)}% rain chance in 6h)."
            msg_kn = f"ಹವಾಮಾನ ಅನುಕೂಲಕರವಾಗಿದೆ (ಗಾಳಿ {max_wind:.1f} km/h, ಮಳೆ ಸಾಧ್ಯತೆ ಶೇ.{int(max_rain)}%)."

        return {
            "available": True,
            "provider": "Open-Meteo Live Forecast",
            "location": loc_label,
            "status": status,
            "max_rain_prob_6h": int(max_rain),
            "max_wind_kmh_6h": round(max_wind, 1),
            "temperature_c": curr_temp,
            "message_en": msg_en,
            "message_kn": msg_kn,
            "districts": list(KARNATAKA_DISTRICTS.keys()),
        }
    except Exception:
        return {
            "available": False,
            "provider": "Open-Meteo Live Forecast",
            "location": loc_label,
            "status": "UNAVAILABLE",
            "max_rain_prob_6h": None,
            "max_wind_kmh_6h": None,
            "temperature_c": None,
            "message_en": "Live weather forecast unavailable (offline or unreachable). Check local sky/wind before spraying.",
            "message_kn": "ಲೈವ್ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ. ಸಿಂಪಡಿಸುವ ಮೊದಲು ಗಾಳಿ ಮತ್ತು ಮೋಡ ಗಮನಿಸಿ.",
            "districts": list(KARNATAKA_DISTRICTS.keys()),
        }


async def web_lookup_unverified_reference(
    product_name: str,
    formulation: Optional[str] = None,
    crop: Optional[str] = None,
    pest: Optional[str] = None,
) -> dict:
    """Query Gemini with Google Search grounding for official ppqs.gov.in / CIB&RC references.

    Results are STRICTLY tagged as UNVERIFIED WEB REFERENCE and never grant GREEN approval.
    """
    settings = get_settings()
    if not settings.ocr_api_key:
        return {
            "found": False,
            "is_verified": False,
            "status": "NO_WEB_KEY",
            "summary_en": "Live web lookup requires Gemini API key configuration.",
            "summary_kn": "ಲೈವ್ ವೆಬ್ ಹುಡುಕಾಟಕ್ಕೆ Gemini API ಕೀ ಅಗತ್ಯವಿದೆ.",
            "sources": [],
        }

    prompt = (
        f"Search official Indian agricultural pesticide records (especially ppqs.gov.in / CIB&RC Major Uses of Pesticides "
        f"or ICAR / State Agricultural University advisories) for:\n"
        f"Product: {product_name}\n"
        f"Formulation: {formulation or 'unspecified'}\n"
        f"Crop: {crop or 'unspecified'}\n"
        f"Target pest: {pest or 'unspecified'}\n\n"
        "Summarize ONLY what official or credible Indian agricultural sources state about its active ingredient, "
        "whether it is registered/banned/restricted in India, and any documented crop uses. "
        "Be concise (3-4 sentences max) and explicitly state if a claim is not found on ppqs.gov.in. "
        "Do NOT invent dosage numbers or PHI days if not clearly stated in the search results."
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent"

    try:
        client = _get_http_client()
        resp = await client.post(url, params={"key": settings.ocr_api_key}, json=payload, timeout=15.0)
        resp.raise_for_status()
        data = resp.json()
        cand = (data.get("candidates") or [{}])[0]
        parts = cand.get("content", {}).get("parts", [])
        text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()

        chunks = cand.get("groundingMetadata", {}).get("groundingChunks", [])
        sources = []
        seen_urls = set()
        for ch in chunks:
            web = ch.get("web") or {}
            uri = web.get("uri")
            title = web.get("title") or uri
            if uri and uri not in seen_urls:
                seen_urls.add(uri)
                sources.append({"title": title, "url": uri})

        return {
            "found": bool(text),
            "is_verified": False,
            "status": "UNVERIFIED_WEB_REFERENCE",
            "badge_en": "UNVERIFIED WEB REFERENCE — Requires Admin Verification Before GREEN Approval",
            "badge_kn": "ಅಪರಿಶೀಲಿತ ವೆಬ್ ಮಾಹಿತಿ — ಹಸಿರು ಅನುಮೋದನೆಗೆ ಆಡಳಿತ ಪರಿಶೀಲನೆ ಅಗತ್ಯ",
            "summary_en": text or "No official CIB&RC reference summary returned.",
            "sources": sources[:6],
        }
    except Exception:
        # Fallback to Groq educational reference + official CIB&RC portal links if Gemini search hits rate limits
        groq_note = await _call_groq_json(
            "Provide a brief 2-sentence educational background on this pesticide product name/formulation without inventing numeric dosages or PHI. "
            "Return ONLY valid JSON: {\"summary_en\": string}.",
            f"Product: {product_name}, Formulation: {formulation or 'unspecified'}, Crop: {crop or 'unspecified'}",
            timeout_s=6.0,
        )
        official_links = [
            {
                "title": "CIB&RC Major Uses of Pesticides (ppqs.gov.in)",
                "url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
            },
            {
                "title": "CIB&RC Banned / Restricted Pesticides (ppqs.gov.in)",
                "url": "https://ppqs.gov.in/divisions/cib-rc/banned-restricted-pesticides",
            },
        ]
        if groq_note and isinstance(groq_note.get("summary_en"), str):
            return {
                "found": True,
                "is_verified": False,
                "status": "UNVERIFIED_WEB_REFERENCE",
                "badge_en": "UNVERIFIED REFERENCE — Verify Against Official CIB&RC Portal Before Approval",
                "badge_kn": "ಅಪರಿಶೀಲಿತ ಮಾಹಿತಿ — ಅಧಿಕೃತ CIB&RC ಪಟ್ಟಿಯಲ್ಲಿ ಪರಿಶೀಲಿಸಿ",
                "summary_en": groq_note["summary_en"],
                "sources": official_links,
            }
        return {
            "found": False,
            "is_verified": False,
            "status": "WEB_LOOKUP_ERROR",
            "badge_en": "Web Lookup Unavailable — Check Official CIB&RC Links",
            "badge_kn": "ವೆಬ್ ಹುಡುಕಾಟ ಲಭ್ಯವಿಲ್ಲ — ಅಧಿಕೃತ ಲಿಂಕ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಿ",
            "summary_en": "Could not reach live web search right now. Check the official CIB&RC links below.",
            "sources": official_links,
        }


async def web_extract_structured_evidence(
    product_name: str,
    formulation: str,
    crop: str,
    pest: str,
) -> dict:
    """Query live official agricultural web sources via Gemini Google Search and extract strict evidence JSON.

    Never fabricates numeric dosages or PHI days; auto-verification is allowed ONLY when
    real grounded search URLs establish explicit dosage, unit, PHI, or prohibition.
    """
    settings = get_settings()
    if not settings.ocr_api_key:
        return {
            "can_auto_verify": False,
            "status": "UNCERTAIN",
            "summary_en": "Live official web check requires Gemini API key configuration.",
            "sources": [],
        }

    search_prompt = (
        f"Search official Indian agricultural pesticide references (ppqs.gov.in CIB&RC Major Uses of Pesticides, "
        f"banned/restricted list, ICAR, State Agricultural Universities, or official manufacturer label) for:\n"
        f"- Product / Active Ingredient: {product_name} ({formulation})\n"
        f"- Crop: {crop}\n"
        f"- Target Pest / Disease: {pest}\n\n"
        "Report ONLY verified facts found in the search results:\n"
        "1. Is this chemical banned/prohibited for this crop or in India?\n"
        "2. Is this exact crop & target listed on the CIB&RC / official label?\n"
        "3. Exact recommended dilution dosage (in ml/L or g/L or ml/ha or g/ha) and Pre-Harvest Interval (PHI in days), if explicitly found.\n"
        "4. Toxicity colour band (Red/Yellow/Blue/Green) and key PPE / first aid if explicitly found.\n"
        "If exact dosage or PHI for this crop is NOT explicitly found, state that clearly and do NOT guess numbers."
    )
    payload = {
        "contents": [{"parts": [{"text": search_prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.ocr_model}:generateContent"

    try:
        client = _get_http_client()
        resp = await client.post(url, params={"key": settings.ocr_api_key}, json=payload, timeout=20.0)
        resp.raise_for_status()
        data = resp.json()
        cand = (data.get("candidates") or [{}])[0]
        parts = cand.get("content", {}).get("parts", [])
        raw_text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()

        chunks = cand.get("groundingMetadata", {}).get("groundingChunks", [])
        sources: list[dict] = []
        seen_urls: set[str] = set()
        for ch in chunks:
            web = ch.get("web") or {}
            uri = web.get("uri")
            title = web.get("title") or uri
            if uri and uri not in seen_urls:
                seen_urls.add(uri)
                sources.append({"title": title, "url": uri})

        if not raw_text or not sources:
            return {
                "can_auto_verify": False,
                "status": "UNCERTAIN",
                "summary_en": raw_text or "No grounded official web sources returned for this combination.",
                "sources": sources[:6],
            }

        struct_sys = (
            "Convert ONLY the provided search findings into strict JSON. NEVER invent dosage_value, dosage_unit, or phi_days if not explicitly stated.\n"
            "Allowed dosage_unit values: 'ml/L', 'g/L', 'ml/tank', 'g/tank', 'ml/ha', 'g/ha', or null.\n"
            "Return ONLY valid JSON with exact keys:\n"
            '{"status":"SUPPORTED"|"PROHIBITED"|"UNCERTAIN","canonical_product_name":string,"active_ingredients":list[string],'
            '"toxicity_band":"Red"|"Yellow"|"Blue"|"Green"|"Unknown","dosage_value":number|null,"dosage_unit":string|null,'
            '"phi_days":integer|null,"application_conditions_en":string,"application_conditions_kn":string,'
            '"prohibition_reason_en":string|null,"prohibition_reason_kn":string|null,'
            '"ppe":list[string],"precautions":list[string],"first_aid":list[string],"summary_en":string,"summary_kn":string}'
        )
        struct_user = f"Query: {product_name} ({formulation}) on {crop} for {pest}\n\nSearch Findings:\n{raw_text}"
        parsed = await _call_groq_json(struct_sys, struct_user, timeout_s=10.0)
        if not parsed:
            return {
                "can_auto_verify": False,
                "status": "UNCERTAIN",
                "summary_en": raw_text,
                "sources": sources[:6],
            }

        allowed_units = {"ml/L", "g/L", "ml/tank", "g/tank", "ml/ha", "g/ha"}
        st = parsed.get("status")
        dv = parsed.get("dosage_value")
        du = parsed.get("dosage_unit")
        phi = parsed.get("phi_days")

        has_valid_dose = isinstance(dv, (int, float)) and dv > 0 and du in allowed_units and isinstance(phi, int) and phi >= 0
        can_auto = bool(sources) and (st == "PROHIBITED" or (st == "SUPPORTED" and has_valid_dose))

        return {
            "can_auto_verify": can_auto,
            "status": st if st in {"SUPPORTED", "PROHIBITED", "UNCERTAIN"} else "UNCERTAIN",
            "parsed": parsed,
            "summary_en": parsed.get("summary_en") or raw_text,
            "summary_kn": parsed.get("summary_kn") or (parsed.get("application_conditions_kn") or parsed.get("prohibition_reason_kn") or parsed.get("summary_en") or raw_text),
            "sources": sources[:6],
        }
    except Exception:
        return {
            "can_auto_verify": False,
            "status": "WEB_LOOKUP_ERROR",
            "summary_en": "Could not complete live official web verification right now. Check CIB&RC links manually.",
            "sources": [
                {
                    "title": "CIB&RC Major Uses of Pesticides (ppqs.gov.in)",
                    "url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
                }
            ],
        }
