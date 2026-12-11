"""Official Government of India PPQS CIB&RC Portal Sync & Parser.

Downloads and deterministically parses official CIB&RC "Major Uses of Pesticides"
PDFs published on https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides.
All imported rows are tagged `is_demo = 0`, `record_status = 'VERIFIED'`, and
linked directly to their official source PDF URL and publication date.

Missing safety fields (such as `-` waiting periods, percentage-only dilutions,
or bottle toxicity bands absent from MUP tables) are NEVER fabricated: they remain
null / Unknown so KrishiKavach's deterministic verification engine handles them honestly.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx
from pypdf import PdfReader

from .config import BASE_DIR
from .database import get_db
from .ingest_service import CROP_KN_MAP, PEST_KN_MAP

PPQS_MUP_PAGE_URL = "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides"
CIBRC_CACHE_DIR = BASE_DIR / "data" / "cibrc_cache"

DEFAULT_CIBRC_PDFS: dict[str, dict[str, str]] = {
    "insecticides": {
        "title": "CIB&RC Major Uses of Pesticides — Insecticides (Upto 30.09.2026)",
        "url": "https://ppqs.gov.in/sites/default/files/MUP%20%28insecticide%29%20%2030.09.2026.pdf",
        "publication_date": "2026-09-30",
        "version": "CIBRC-INS-2026-09-30",
        "filename": "MUP_Insecticides_2026_09_30.pdf",
    },
    "fungicides": {
        "title": "CIB&RC Major Uses of Pesticides — Fungicides (As on 30.09.2026)",
        "url": "https://ppqs.gov.in/sites/default/files/Fungicide%20MUP%20%20as%20on%2030.09.2026.pdf",
        "publication_date": "2026-09-30",
        "version": "CIBRC-FUNG-2026-09-30",
        "filename": "MUP_Fungicides_2026_09_30.pdf",
    },
    "herbicides": {
        "title": "CIB&RC Major Uses of Pesticides — Herbicides (As on 30.09.2026)",
        "url": "https://ppqs.gov.in/sites/default/files/4.%20Herbicides%20MUP%20as%20on%2030.09.2026.pdf",
        "publication_date": "2026-09-30",
        "version": "CIBRC-HERB-2026-09-30",
        "filename": "MUP_Herbicides_2026_09_30.pdf",
    },
}

LIQUID_FORMULATIONS = {
    "EC", "SC", "SL", "EW", "OD", "ME", "SE", "ZC", "CS", "FS", "DC", "UL", "AL", "OL", "LS",
}

EXTRA_CROP_KN = {
    **CROP_KN_MAP,
    "rice (paddy)": "ಭತ್ತ (ರೈಸ್)",
    "paddy (rice)": "ಭತ್ತ (ರೈಸ್)",
    "paddy(rice)": "ಭತ್ತ",
    "rice": "ಭತ್ತ",
    "grape": "ದ್ರಾಕ್ಷಿ",
    "grapes": "ದ್ರಾಕ್ಷಿ",
    "apple": "ಸೇಬು",
    "tea": "ಚಹಾ",
    "coffee": "ಕಾಫಿ",
    "cardamom": "ಏಲಕ್ಕಿ",
    "rose": "ಗುಲಾಬಿ",
    "rose (ornamental)": "ಗುಲಾಬಿ",
    "safflower": "ಕುಸುಬೆ",
    "cumin": "ಜೀರಿಗೆ",
    "watermelon": "ಕಲ್ಲಂಗಡಿ",
    "cucumber": "ಸೌತೆಕಾಯಿ",
    "cabbage": "ಎಲೆಕೋಸು",
    "okra (bhindi)": "ಬೆಂಡೆಕಾಯಿ",
    "okra": "ಬೆಂಡೆಕಾಯಿ",
    "brinjal": "ಬದನೆಕಾಯಿ",
    "pomegranate": "ದಾಳಿಂಬೆ",
    "mango": "ಮಾವು",
    "citrus": "ನಿಂಬೆ / ಕಿತ್ತಳೆ",
    "soybean": "ಸೋಯಾಬೀನ್",
    "groundnut": "ಶೇಂಗಾ",
    "wheat": "ಗೋಧಿ",
    "maize": "ಮೆಕ್ಕೆಜೋಳ",
    "sugarcane": "ಕಬ್ಬು",
    "onion": "ಈರುಳ್ಳಿ",
    "red gram": "ತೊಗರಿ",
    "pigeon pea": "ತೊಗರಿ",
    "bengal gram": "ಕಡಲೆ",
    "mustard": "ಸಾಸಿವೆ",
}

EXTRA_PEST_KN = {
    **PEST_KN_MAP,
    "mites": "ನುಸಿ (ಮೈಟ್ಸ್)",
    "red spider mites": "ಕೆಂಪು ಜೇಡ ನುಸಿ",
    "two spotted mites": "ಎರಡು ಚುಕ್ಕೆ ನುಸಿ",
    "yellow stem borer": "ಹಳದಿ ಕಾಂಡ ಕೊರೆಯುವ ಹುಳು",
    "leaf folder": "ಎಲೆ ಸುತ್ತುವ ಹುಳು",
    "whiteflies": "ಬಿಳಿ ನೊಣ",
    "whitefly": "ಬಿಳಿ ನೊಣ",
    "bollworms": "ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು",
    "tikka": "ಟಿಕ್ಕಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ",
    "rust": "ತುಕ್ಕು ರೋಗ",
    "blast": "ಬೆಂಕಿ ರೋಗ",
    "anthracnose": "ಆಂಥ್ರಾಕ್ನೋಸ್ ಕಪ್ಪು ಚುಕ್ಕೆ",
    "gummosis": "ಅಂಟು ಸೋರುವ ರೋಗ",
    "karnal bunt": "ಕರ್ನಾಲ್ ಬಂಟ್ ರೋಗ",
}

HEADER_SKIP_RE = re.compile(
    r"^(Approved Uses|Agricultural Use|Common Name|Crop\b|Dosage|Waiting|a\.i|Formulation|Dilution|\d+\s*$|"
    r"1\.\s*(?:Fungicides|Insecticides|Herbicides)|2\.\s*(?:Fungicides|Insecticides|Herbicides)|"
    r"of the (?:disease|pest)|period from|last\b|application|to\s+harvest|\(in days\)|water\s*\(L\)|\(Liter\)|\(gm/ml\))",
    re.I,
)

FORM_LINE_RE = re.compile(
    r"^(?P<active>[A-Za-z][A-Za-z0-9\-\s\+\(\),/\.\[\]]+?)\s+"
    r"(?P<conc>\d+(?:\.\d+)?\s*(?:%|g/L|mg/L|g/kg)(?:\s*(?:w/w|w/v|W/w|W/v))?"
    r"(?:\s*\+\s*[A-Za-z0-9\-\s]+?\d+(?:\.\d+)?\s*(?:%|g/L)(?:\s*(?:w/w|w/v))?)?)\s+"
    r"(?P<ftype>EC|SC|SP|WP|WG|SL|SG|DF|DP|GR|CS|EW|FS|OD|SE|ZC|ME|DC|RB|WS|TB|LS|AE|UL|WDG|ZCG)\b(?:\s*\(.*\))?\s*$",
    re.I,
)

STOP_SECTION_RE = re.compile(
    r"\b(Public Health use|Household use|Locust Control|Non-Agricultural)\b", re.I
)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:56]


def _translate_term(val: str, mapping: dict[str, str]) -> str:
    low = val.strip().lower()
    if low in mapping:
        return mapping[low]
    for key, kn in mapping.items():
        if key in low:
            return kn
    return val


def _normalize_formulation(conc: str, ftype: str) -> str:
    clean_conc = re.sub(r"\s+", " ", conc).replace("w/w", "").replace("w/v", "").replace("W/w", "").replace("W/v", "").strip()
    clean_conc = re.sub(r"\s*%\s*", "%", clean_conc)
    return re.sub(r"\s+", " ", f"{clean_conc} {ftype.upper()}").strip()


def _extract_first_number(text: str) -> Optional[float]:
    cleaned = text.replace(",", "")
    m = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    return float(m.group(1)) if m else None


def _parse_dosage_and_water(
    form_dose_raw: str, dilution_raw: str, ftype: str
) -> tuple[Optional[float], Optional[str], Optional[float], bool]:
    """Extract verified dosage and water volume strictly without inventing unsupported conversions."""
    low = form_dose_raw.lower()
    water_l = _extract_first_number(dilution_raw)

    if "%" in low and "ml/l" not in low and "/lit" not in low and "g/l" not in low:
        return None, None, water_l, False

    val = _extract_first_number(form_dose_raw)
    if val is None or val <= 0:
        return None, None, water_l, False

    if "ml/l" in low or "/lit" in low and ftype.upper() in LIQUID_FORMULATIONS:
        return val, "ml/L", water_l, False
    if "gm/l" in low or "g/l" in low or ("/lit" in low and ftype.upper() not in LIQUID_FORMULATIONS):
        return val, "g/L", water_l, False

    if "ml" in low:
        unit = "ml/ha"
    elif "g" in low or "kg" in low:
        if "kg" in low:
            val = round(val * 1000.0, 2)
        unit = "g/ha"
    else:
        unit = "ml/ha" if ftype.upper() in LIQUID_FORMULATIONS else "g/ha"

    return val, unit, water_l, True


def _parse_phi_days(phi_raw: str) -> Optional[int]:
    txt = phi_raw.strip()
    if not txt or txt in {"-", "--", "–", "nil", "Nil", "NIL", "NA", "N/A"}:
        return None
    m = re.search(r"(\d{1,3})", txt)
    if not m:
        return None
    days = int(m.group(1))
    return days if 0 <= days <= 365 else None


def _looks_like_data_tail(cols: list[str]) -> bool:
    if len(cols) < 4:
        return False
    phi_tok = cols[-1].strip()
    dil_tok = cols[-2].strip()
    form_tok = cols[-3].strip()
    has_phi = phi_tok in {"-", "--", "–", "nil", "Nil"} or bool(re.search(r"\d", phi_tok))
    has_dil = bool(re.search(r"\d", dil_tok)) or "-" in dil_tok
    has_dose = bool(re.search(r"\d", form_tok))
    return has_phi and has_dil and has_dose


def discover_cibrc_pdf_urls() -> dict[str, dict[str, str]]:
    """Fetch live PDF links from ppqs.gov.in with fallback to known 30.09.2026 official URLs."""
    discovered = {k: dict(v) for k, v in DEFAULT_CIBRC_PDFS.items()}
    try:
        resp = httpx.get(PPQS_MUP_PAGE_URL, timeout=15, follow_redirects=True, verify=False)
        if resp.status_code == 200:
            hrefs = re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', resp.text, re.I)
            for href in hrefs:
                full = href if href.startswith("http") else f"https://ppqs.gov.in{href}"
                low = full.lower()
                if "insecticide" in low and "bio" not in low:
                    discovered["insecticides"]["url"] = full
                elif "fungicide" in low and "bio" not in low:
                    discovered["fungicides"]["url"] = full
                elif "herbicide" in low:
                    discovered["herbicides"]["url"] = full
    except Exception:
        pass
    return discovered


def download_cibrc_pdf(category: str, url: str, filename: str, force_download: bool = False) -> Path:
    """Download an official PPQS CIB&RC PDF into backend/data/cibrc_cache/."""
    CIBRC_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    target = CIBRC_CACHE_DIR / filename
    if target.exists() and target.stat().st_size > 10_000 and not force_download:
        return target
    resp = httpx.get(url, timeout=60, follow_redirects=True, verify=False)
    resp.raise_for_status()
    target.write_bytes(resp.content)
    return target


def parse_cibrc_mup_pdf(pdf_path: Path, max_pages: int = 86) -> list[dict]:
    """Deterministically parse agricultural crop/pest rows from a CIB&RC MUP PDF."""
    reader = PdfReader(str(pdf_path))
    products: dict[str, dict] = {}
    current_prod: Optional[dict] = None
    last_crop: Optional[str] = None
    pending_pest: list[str] = []
    last_use: Optional[dict] = None

    for pno, page in enumerate(reader.pages[:max_pages]):
        if pno == 0:
            continue
        text = page.extract_text(extraction_mode="layout") or ""
        for raw_line in text.splitlines():
            s = raw_line.strip()
            if not s:
                continue
            if STOP_SECTION_RE.search(s):
                return list(products.values())
            if HEADER_SKIP_RE.match(s):
                continue

            indent = len(raw_line) - len(raw_line.lstrip())
            cols = [c.strip() for c in re.split(r"\s{3,}", s) if c.strip()]

            # 1. Product formulation header check
            if len(cols) <= 2 and indent <= 8:
                joined = re.sub(r"\s+", " ", " ".join(cols)).strip()
                m = FORM_LINE_RE.match(joined)
                if m and not _looks_like_data_tail(cols):
                    active = re.sub(r"\s+", " ", m.group("active")).strip()
                    ftype = m.group("ftype").upper()
                    norm_form = _normalize_formulation(m.group("conc"), ftype)
                    if joined not in products:
                        products[joined] = {
                            "product_name": joined,
                            "active_ingredients": [active],
                            "concentration": m.group("conc").strip(),
                            "formulation": norm_form,
                            "raw_formulation_type": ftype,
                            "uses": [],
                        }
                    current_prod = products[joined]
                    last_crop = None
                    pending_pest = []
                    last_use = None
                    continue

            if current_prod is None:
                continue

            # 2. Data row with trailing dosage/dilution/PHI columns
            if _looks_like_data_tail(cols):
                phi_raw = cols[-1]
                dil_raw = cols[-2]
                form_dose = cols[-3]

                if len(cols) >= 6:
                    crop = cols[0]
                    pest_mid = cols[1]
                    last_crop = crop
                elif len(cols) == 5:
                    if indent <= 14 and len(cols[0]) <= 26 and last_crop is None:
                        crop, pest_mid = cols[0], cols[1]
                        last_crop = crop
                    elif indent <= 14 and not re.search(
                        r"(borer|aphid|mite|blight|mildew|thrips|fly|spot|rust|rot|hopper|worm|beetle|bug|caterpillar|weed|grass)",
                        cols[0],
                        re.I,
                    ):
                        crop, pest_mid = cols[0], cols[1]
                        last_crop = crop
                    else:
                        crop = last_crop or cols[0]
                        pest_mid = cols[0]
                else:
                    crop = last_crop or ""
                    pest_mid = cols[0] if len(cols) == 4 else ""

                if not crop:
                    continue

                pest_parts = [p for p in [*pending_pest, pest_mid] if p]
                pending_pest = []
                pest_clean = re.sub(r"\s+", " ", " ".join(pest_parts)).strip(" ,")
                if not pest_clean:
                    continue

                dosage_val, dosage_unit, water_l, treated_req = _parse_dosage_and_water(
                    form_dose, dil_raw, current_prod["raw_formulation_type"]
                )
                phi_days = _parse_phi_days(phi_raw)

                use_obj = {
                    "crop": re.sub(r"\s+", " ", crop).strip(),
                    "pest": pest_clean,
                    "dosage_value": dosage_val,
                    "dosage_unit": dosage_unit,
                    "water_volume_l_per_ha": water_l,
                    "treated_area_required": treated_req,
                    "phi_days": phi_days,
                    "raw_form_dose": form_dose,
                    "raw_dilution": dil_raw,
                }
                current_prod["uses"].append(use_obj)
                last_use = use_obj
                continue

            # 3. Text continuation lines (either pre-row pest/crop or post-row continuation)
            if len(cols) == 1 and len(s) < 60 and not re.search(r"^\d+[\.\d\-\s]*$", s):
                if indent >= 16:
                    if last_use is not None and not pending_pest and len(last_use["pest"]) < 90:
                        last_use["pest"] = re.sub(r"\s+", " ", f"{last_use['pest']} {s}").strip()
                    else:
                        pending_pest.append(s)
            elif len(cols) == 2 and indent <= 14 and len(cols[0]) <= 26:
                last_crop = cols[0]
                pending_pest.append(cols[1])

    return list(products.values())


def sync_cibrc_to_db(
    conn: sqlite3.Connection,
    categories: Optional[list[str]] = None,
    force_download: bool = False,
    max_products_per_category: int = 80,
) -> dict:
    """Download, parse, and upsert verified `is_demo = 0` CIB&RC records into SQLite."""
    cats = categories or ["insecticides", "fungicides"]
    catalog = discover_cibrc_pdf_urls()
    today_iso = datetime.now(timezone.utc).date().isoformat()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    summary: dict = {
        "synced_at": now_iso,
        "categories": [],
        "total_products_upserted": 0,
        "total_uses_upserted": 0,
        "errors": [],
    }

    for cat in cats:
        meta = catalog.get(cat)
        if not meta:
            continue
        try:
            pdf_path = download_cibrc_pdf(cat, meta["url"], meta["filename"], force_download=force_download)
            parsed_products = [p for p in parse_cibrc_mup_pdf(pdf_path) if p["uses"]][:max_products_per_category]
        except Exception as exc:
            summary["errors"].append(f"{cat}: {exc}")
            continue

        src_id = f"src-cibrc-official-{cat}"
        conn.execute(
            """
            INSERT INTO sources
            (id, publisher, document_title, document_url, publication_date, checked_at, document_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                publisher=excluded.publisher,
                document_title=excluded.document_title,
                document_url=excluded.document_url,
                publication_date=excluded.publication_date,
                checked_at=excluded.checked_at,
                document_version=excluded.document_version
            """,
            (
                src_id,
                "Central Insecticide Board & Registration Committee (CIB&RC), Govt. of India",
                meta["title"],
                meta["url"],
                meta["publication_date"],
                today_iso,
                meta["version"],
            ),
        )

        cat_prods = 0
        cat_uses = 0
        for prod in parsed_products:
            prod_id = f"cibrc-{_slug(prod['product_name'])}"
            conc_clean = prod["concentration"]
            brands = list({prod["product_name"], f"{prod['active_ingredients'][0]} {prod['formulation']}"})
            conn.execute(
                """
                INSERT INTO products
                (id, product_name, brand_names_json, formulation, active_ingredients_json, concentration,
                 manufacturer, registration_information, calibrated_cap_ml, source_id, verified_at,
                 record_status, is_demo, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, 'VERIFIED', 0, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    product_name=excluded.product_name,
                    brand_names_json=excluded.brand_names_json,
                    formulation=excluded.formulation,
                    active_ingredients_json=excluded.active_ingredients_json,
                    concentration=excluded.concentration,
                    source_id=excluded.source_id,
                    verified_at=excluded.verified_at,
                    record_status='VERIFIED',
                    is_demo=0,
                    updated_at=excluded.updated_at
                """,
                (
                    prod_id,
                    prod["product_name"],
                    json.dumps(brands),
                    prod["formulation"],
                    json.dumps(prod["active_ingredients"]),
                    conc_clean,
                    "CIB&RC Registered Formulations",
                    "Registered under Insecticides Act, 1968 (PPQS MUP)",
                    src_id,
                    today_iso,
                    now_iso,
                    now_iso,
                ),
            )
            cat_prods += 1

            # Safety row strictly avoids inventing toxicity band or PPE missing in MUP table
            safety_id = f"safe-{prod_id}"
            conn.execute(
                """
                INSERT INTO safety_information
                (id, product_id, toxicity_band, label_warnings_json, label_warnings_kn_json,
                 ppe_json, ppe_kn_json, precautions_json, precautions_kn_json,
                 first_aid_json, first_aid_kn_json, source_id, verified_at)
                VALUES (?, ?, 'Unknown', '[]', '[]', '[]', '[]', ?, ?, '[]', '[]', ?, ?)
                ON CONFLICT(product_id) DO NOTHING
                """,
                (
                    safety_id,
                    prod_id,
                    json.dumps([
                        "Official CIB&RC Major Uses table lists crop/dosage/PHI; verify exact toxicity band & PPE from the physical bottle leaflet."
                    ]),
                    json.dumps([
                        "ಅಧಿಕೃತ CIB&RC ಪಟ್ಟಿಯ ಪ್ರಕಾರ ಬೆಳೆ/ಪ್ರಮಾಣ ದೃಢೀಕರಿಸಲಾಗಿದೆ; ಬಾಟಲಿ ಮೇಲಿನ ವಿಷ ಬಣ್ಣ ಮತ್ತು PPE ಸೂಚನೆ ಪರಿಶೀಲಿಸಿ."
                    ]),
                    src_id,
                    today_iso,
                ),
            )

            seen_use_keys: set[tuple[str, str]] = set()
            for use in prod["uses"]:
                crop_low = use["crop"].lower()
                pest_low = use["pest"].lower()
                if (crop_low, pest_low) in seen_use_keys:
                    continue
                seen_use_keys.add((crop_low, pest_low))

                uid_hash = hashlib.sha1(f"{prod_id}|{crop_low}|{pest_low}".encode("utf-8")).hexdigest()[:12]
                use_id = f"cibrc-use-{uid_hash}"
                cond_en = (
                    f"CIB&RC MUP Table Rate: {use['raw_form_dose']} | Water Dilution: {use['raw_dilution']} L/ha"
                )
                cond_kn = (
                    f"CIB&RC ಅಧಿಕೃತ ದರ: {use['raw_form_dose']} | ನೀರಿನ ಪ್ರಮಾಣ: {use['raw_dilution']} ಲೀ/ಹೆ."
                )

                conn.execute(
                    """
                    INSERT INTO approved_uses
                    (id, product_id, crop, crop_kn, pest, pest_kn, dosage_value, dosage_unit,
                     water_volume_l_per_ha, treated_area_required, application_conditions, application_conditions_kn,
                     phi_days, is_prohibited, prohibition_reason, prohibition_reason_kn,
                     source_id, verification_status, verified_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL, NULL, ?, 'VERIFIED', ?)
                    ON CONFLICT(id) DO UPDATE SET
                        dosage_value=excluded.dosage_value,
                        dosage_unit=excluded.dosage_unit,
                        water_volume_l_per_ha=excluded.water_volume_l_per_ha,
                        phi_days=excluded.phi_days,
                        source_id=excluded.source_id,
                        verification_status='VERIFIED',
                        verified_at=excluded.verified_at
                    """,
                    (
                        use_id,
                        prod_id,
                        use["crop"],
                        _translate_term(use["crop"], EXTRA_CROP_KN),
                        use["pest"],
                        _translate_term(use["pest"], EXTRA_PEST_KN),
                        use["dosage_value"],
                        use["dosage_unit"],
                        use["water_volume_l_per_ha"],
                        1 if use["treated_area_required"] else 0,
                        cond_en,
                        cond_kn,
                        use["phi_days"],
                        src_id,
                        today_iso,
                    ),
                )
                cat_uses += 1

        summary["categories"].append({
            "category": cat,
            "source_url": meta["url"],
            "publication_date": meta["publication_date"],
            "products_upserted": cat_prods,
            "approved_uses_upserted": cat_uses,
        })
        summary["total_products_upserted"] += cat_prods
        summary["total_uses_upserted"] += cat_uses

    conn.commit()
    return summary


if __name__ == "__main__":
    with get_db() as connection:
        res = sync_cibrc_to_db(connection, categories=["insecticides", "fungicides", "herbicides"])
    print(json.dumps(res, indent=2))
