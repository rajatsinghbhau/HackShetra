"""KrishiKavach FastAPI Application."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from .ai_engine import (
    ai_explain_verification,
    ai_match_product_alias,
    ai_normalize_crop_pest,
    ai_parse_free_text_query,
    get_spray_weather_advisory,
    run_label_scan,
    understand_and_answer_farmer_utterance,
    understand_farmer_utterance,
    validate_uploaded_image,
    web_extract_structured_evidence,
    web_lookup_unverified_reference,
)
from .cibrc_sync import sync_cibrc_to_db
from .config import get_settings
from .crop_disease_service import (
    BENCHMARK_METADATA,
    analyze_crop_problem,
    evaluate_target_class_mismatch,
)
from .database import backup_database, get_db, init_db
from .dosage_calculator import calculate_verified_dosage
from .pg_export import generate_postgres_sql
from .soil_service import (
    KARNATAKA_DISTRICTS,
    analyze_soil_photo_gemini,
    evaluate_soil_efficiency_profile,
    fetch_live_soil_and_weather,
    recommend_verified_pesticides_for_soil,
)
from .ingest_service import (
    SAMPLE_CIBRC_BULLETIN_TEXT,
    commit_ingested_records,
    extract_text_from_upload,
    parse_regulatory_document,
)
from .models import (
    AIQuickVerifyRequest,
    AdminIngestCommitRequest,
    AdminProductCreateRequest,
    AdminProductUpdateRequest,
    AdminSourceCreateRequest,
    CalculateDoseRequest,
    ConfirmProductRequest,
    ConfirmProductResponse,
    SprayRecordCreateRequest,
    StagingQueueCreateRequest,
    TargetCompatibilityCheckRequest,
    TraceabilityCheckRequest,
    VerificationDecision,
    VerifyUseRequest,
    VoiceTTSRequest,
    VoiceUnderstandRequest,
    WebLookupRequest,
)
from .seed_data import ensure_seeded, seed_demo_data
from .spray_service import (
    calculate_harvest_reminders,
    create_spray_record,
    get_spray_passport,
    list_spray_records,
)
from .traceability_service import REGULATORY_CONTEXT, verify_bottle_traceability
from .verification_engine import (
    check_duplicate_active_ingredient,
    find_product_candidates,
    verify_pesticide_use,
)
from .voice_service import synthesize_speech, transcribe_speech


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("krishikavach")


# Simple sliding-window rate limiter for AI/scan endpoints
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(request: Request) -> None:
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _rate_buckets[client_ip]
    while bucket and now - bucket[0] > 60.0:
        bucket.popleft()
    if len(bucket) >= settings.krishikavach_rate_limit_per_min:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many scan/AI requests. Please wait a minute and try again.",
        )
    bucket.append(now)


def require_admin(x_admin_token: Optional[str] = Header(default=None)) -> None:
    settings = get_settings()
    if not x_admin_token or not hmac.compare_digest(x_admin_token, settings.krishikavach_admin_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorised administrator token required.",
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    ensure_seeded()
    logger.info("KrishiKavach backend initialized.")
    yield


app = FastAPI(
    title="KrishiKavach API",
    description=(
        "AI-powered Pesticide-Use Verification and Farmer-Safety Assistant API. "
        "Core rule: AI reads. Verified data provides evidence. Rules calculate. Uncertainty stops approval."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def safe_exception_handler(_: Request, exc: Exception):
    logger.error("Unhandled backend error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


@app.get("/api/health", tags=["System"])
def health_check():
    cfg = get_settings()
    with get_db() as conn:
        prod_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        latest_ver = conn.execute("SELECT MAX(verified_at) FROM products WHERE record_status = 'VERIFIED'").fetchone()[0]
        live_sprays = conn.execute("SELECT COUNT(*) FROM spray_records WHERE is_demo = 0").fetchone()[0]
        demo_sprays = conn.execute("SELECT COUNT(*) FROM spray_records WHERE is_demo = 1").fetchone()[0]

    return {
        "status": "ok",
        "service": "KrishiKavach",
        "environment": cfg.krishikavach_env,
        "providers": {
            "ai": cfg.ai_provider,
            "ocr": cfg.ocr_provider,
            "voice": cfg.voice_provider,
        },
        "database": {
            "verified_products_count": prod_count,
            "last_verified_at": latest_ver,
            "live_spray_records": live_sprays,
            "demo_spray_records": demo_sprays,
        },
    }


@app.post("/api/scan", tags=["Scan & AI"])
async def scan_pesticide_label(
    request: Request,
    image: Optional[UploadFile] = File(default=None),
    sample_key: Optional[str] = Form(default=None),
    ocr_text: Optional[str] = Form(default=None),
):
    check_rate_limit(request)
    filename = None
    raw_bytes = None
    content_type = None
    if image is not None:
        raw_bytes = await image.read()
        ok, err_msg = validate_uploaded_image(raw_bytes, image.content_type)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)
        filename = image.filename
        content_type = image.content_type

    with get_db() as conn:
        result = await run_label_scan(
            conn,
            sample_key=sample_key,
            ocr_text_override=ocr_text,
            filename=filename,
            image_bytes=raw_bytes,
            content_type=content_type,
        )
    return result


@app.post("/api/confirm-product", response_model=ConfirmProductResponse, tags=["Verification"])
def confirm_product(req: ConfirmProductRequest):
    if not req.farmer_confirmed:
        return ConfirmProductResponse(
            confirmed=False,
            match_status="UNCONFIRMED",
            decision_hint=VerificationDecision.YELLOW,
            message_en="Farmer confirmation checkbox is required before verification.",
            message_kn="ಮುಂದುವರಿಯುವ ಮೊದಲು ರೈತರು ಔಷಧಿಯ ಹೆಸರನ್ನು ದೃಢೀಕರಿಸಬೇಕು.",
        )

    with get_db() as conn:
        row = None
        if req.product_id:
            row = conn.execute("SELECT * FROM products WHERE id = ?", (req.product_id,)).fetchone()
        if row is None:
            candidates = find_product_candidates(conn, req.product_name)
            if len(candidates) == 1:
                row = candidates[0]
            elif len(candidates) > 1:
                exact = [c for c in candidates if c["formulation"].strip().lower() == req.formulation.strip().lower()]
                if len(exact) == 1:
                    row = exact[0]

        if row is None:
            return ConfirmProductResponse(
                confirmed=True,
                match_status="NOT_FOUND",
                decision_hint=VerificationDecision.YELLOW,
                message_en=f"'{req.product_name}' is not in the verified pesticide library. Verification will return YELLOW (cannot verify).",
                message_kn=f"'{req.product_name}' ಪರಿಶೀಲಿತ ಪಟ್ಟಿಯಲ್ಲಿಲ್ಲ. ಹಸಿರು ಅನುಮೋದನೆ ಸಿಗುವುದಿಲ್ಲ.",
            )

        if row["formulation"].strip().lower() != req.formulation.strip().lower():
            return ConfirmProductResponse(
                confirmed=True,
                matched_product_id=row["id"],
                match_status="FORMULATION_MISMATCH",
                decision_hint=VerificationDecision.YELLOW,
                message_en=f"Formulation mismatch: entered '{req.formulation}', verified record is '{row['formulation']}'.",
                message_kn=f"ರೂಪ ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ: ನಮೂದಿಸಿದ್ದು '{req.formulation}', ದಾಖಲೆ '{row['formulation']}'.",
            )

        product_dict = {
            "id": row["id"],
            "product_name": row["product_name"],
            "brand_names": json.loads(row["brand_names_json"]),
            "formulation": row["formulation"],
            "active_ingredients": json.loads(row["active_ingredients_json"]),
            "concentration": row["concentration"],
            "manufacturer": row["manufacturer"],
            "registration_information": row["registration_information"],
            "calibrated_cap_ml": row["calibrated_cap_ml"],
            "verified_at": row["verified_at"],
            "record_status": row["record_status"],
            "is_demo": bool(row["is_demo"]),
        }
        return ConfirmProductResponse(
            confirmed=True,
            matched_product_id=row["id"],
            match_status="EXACT_MATCH",
            decision_hint=VerificationDecision.GREEN,
            message_en="Product and formulation matched in verified library. Proceed to crop & pest check.",
            message_kn="ಔಷಧಿ ಮತ್ತು ಪ್ರಮಾಣ ದೃಢಪಟ್ಟಿದೆ. ಈಗ ಬೆಳೆ ಮತ್ತು ಕೀಟವನ್ನು ಪರಿಶೀಲಿಸಿ.",
            product=product_dict,
        )


@app.post("/api/verify-use", tags=["Verification"])
async def verify_use(req: VerifyUseRequest):
    t0 = time.perf_counter()
    norm_info = None
    effective_req = req

    with get_db() as conn:
        if req.use_ai_assist and not req.is_offline_cache and req.farmer_confirmed_product:
            resolved_pid = req.product_id
            if not resolved_pid and not find_product_candidates(conn, req.product_name):
                resolved_pid = await ai_match_product_alias(conn, req.product_name, req.formulation)
            norm_info = await ai_normalize_crop_pest(conn, resolved_pid, req.crop, req.pest)
            effective_req = req.model_copy(
                update={
                    "product_id": resolved_pid,
                    "crop": norm_info["canonical_crop"],
                    "pest": norm_info["canonical_pest"],
                }
            )
        result = verify_pesticide_use(conn, effective_req)
        actives_to_check = (result.matched_product or {}).get("active_ingredients") or (
            [effective_req.active_ingredient] if effective_req.active_ingredient else []
        )
        if actives_to_check:
            result.active_ingredient_alert = check_duplicate_active_ingredient(
                conn, actives_to_check, effective_req.crop
            )

    if req.use_ai_assist and not req.is_offline_cache:
        ai_summary = await ai_explain_verification(
            result.model_dump(),
            query_context={
                "product_name": effective_req.product_name,
                "formulation": effective_req.formulation,
                "crop": effective_req.crop,
                "pest": effective_req.pest,
            },
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        result.ai_assist = {
            "enabled": True,
            "ai_model": get_settings().ai_model,
            "normalization": norm_info,
            "summary_en": ai_summary["summary_en"] if ai_summary else result.explanation_en,
            "summary_kn": ai_summary["summary_kn"] if ai_summary else result.explanation_kn,
            "unverified_ai_note": bool(ai_summary and ai_summary.get("unverified_ai_note")),
            "used_llm_summary": bool(ai_summary),
            "latency_ms": elapsed_ms,
        }

    return result


@app.post("/api/ai/quick-verify", tags=["Scan & AI"])
async def ai_quick_verify(request: Request, req: AIQuickVerifyRequest):
    """Parse any natural-language farmer query with AI + verify strictly via deterministic rules."""
    check_rate_limit(request)
    t0 = time.perf_counter()
    with get_db() as conn:
        parsed = await ai_parse_free_text_query(conn, req.query)
        ver_req = VerifyUseRequest(
            product_id=parsed.get("product_id"),
            product_name=parsed["product_name"],
            formulation=parsed["formulation"],
            crop=parsed["crop"],
            pest=parsed["pest"],
            farmer_confirmed_product=True,
        )
        result = verify_pesticide_use(conn, ver_req)

    ai_summary = await ai_explain_verification(
        result.model_dump(),
        query_context={
            "product_name": ver_req.product_name,
            "formulation": ver_req.formulation,
            "crop": ver_req.crop,
            "pest": ver_req.pest,
        },
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "query": req.query,
        "ai_parsed": parsed,
        "verification": result,
        "ai_summary": ai_summary,
        "latency_ms": elapsed_ms,
    }


@app.post("/api/ai/run-test-suite", tags=["Scan & AI"])
async def ai_run_test_suite(request: Request):
    """Execute parallel AI + deterministic rule verification test suite across key scenarios."""
    check_rate_limit(request)
    t0 = time.perf_counter()
    cases = [
        {"id": "AI-1", "query": "Can I spray Coragen on Mirchi for worm?", "expected": "GREEN"},
        {"id": "AI-2", "query": "Use Monocrotophos 36% SL on Cotton for aphids", "expected": "RED"},
        {"id": "AI-3", "query": "Spray Mystery Brand 50% EC on Tomato", "expected": "YELLOW"},
        {"id": "AI-4", "query": "Confidor 17.8% SL for Cotton jassids", "expected": "GREEN"},
        {"id": "AI-5", "query": "Mancozeb 75% WP on Tomato early blight", "expected": "YELLOW"},
    ]

    async def _run_case(case: dict) -> dict:
        c_t0 = time.perf_counter()
        with get_db() as conn:
            parsed = await ai_parse_free_text_query(conn, case["query"])
            result = verify_pesticide_use(
                conn,
                VerifyUseRequest(
                    product_id=parsed.get("product_id"),
                    product_name=parsed["product_name"],
                    formulation=parsed["formulation"],
                    crop=parsed["crop"],
                    pest=parsed["pest"],
                    farmer_confirmed_product=True,
                ),
            )
        return {
            "id": case["id"],
            "query": case["query"],
            "expected": case["expected"],
            "actual": result.decision.value,
            "passed": result.decision.value == case["expected"],
            "ai_parsed": parsed,
            "reason_en": result.reason_en,
            "latency_ms": round((time.perf_counter() - c_t0) * 1000, 1),
        }

    results = await asyncio.gather(*(_run_case(c) for c in cases))
    passed_count = sum(1 for r in results if r["passed"])
    return {
        "total": len(results),
        "passed": passed_count,
        "all_passed": passed_count == len(results),
        "total_latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        "results": results,
    }


@app.post("/api/calculate-dose", tags=["Dosage"])
def calculate_dose(req: CalculateDoseRequest):
    with get_db() as conn:
        result = calculate_verified_dosage(conn, req)
    return result


@app.get("/api/products", tags=["Library"])
def list_products(
    search: Optional[str] = Query(default=None),
    include_demo: bool = Query(default=True),
):
    strict = get_settings().production_strict_mode
    effective_include_demo = False if strict else include_demo
    with get_db() as conn:
        query = """
            SELECT p.*, s.publisher, s.document_title, s.document_url, s.publication_date, s.checked_at,
                   si.toxicity_band
            FROM products p
            JOIN sources s ON s.id = p.source_id
            LEFT JOIN safety_information si ON si.product_id = p.id
        """
        params: list = []
        clauses: list[str] = []
        if not effective_include_demo:
            clauses.append("p.is_demo = 0")
        if search:
            clauses.append("(lower(p.product_name) LIKE ? OR lower(p.brand_names_json) LIKE ? OR lower(p.active_ingredients_json) LIKE ?)")
            like = f"%{search.strip().lower()}%"
            params.extend([like, like, like])
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY p.is_demo ASC, p.product_name ASC"

        rows = conn.execute(query, params).fetchall()
        uses_by_prod: dict[str, list[dict]] = {}
        for u in conn.execute(
            "SELECT id, product_id, crop, crop_kn, pest, pest_kn, dosage_value, dosage_unit, phi_days, is_prohibited, verification_status FROM approved_uses"
        ).fetchall():
            uses_by_prod.setdefault(u["product_id"], []).append(dict(u))

        products = []
        for r in rows:
            uses = uses_by_prod.get(r["id"], [])
            products.append(
                {
                    "id": r["id"],
                    "product_name": r["product_name"],
                    "brand_names": json.loads(r["brand_names_json"]),
                    "formulation": r["formulation"],
                    "active_ingredients": json.loads(r["active_ingredients_json"]),
                    "concentration": r["concentration"],
                    "manufacturer": r["manufacturer"],
                    "registration_information": r["registration_information"],
                    "calibrated_cap_ml": r["calibrated_cap_ml"],
                    "toxicity_band": r["toxicity_band"],
                    "record_status": r["record_status"],
                    "verified_at": r["verified_at"],
                    "is_demo": bool(r["is_demo"]),
                    "source": {
                        "id": r["source_id"],
                        "publisher": r["publisher"],
                        "document_title": r["document_title"],
                        "document_url": r["document_url"],
                        "publication_date": r["publication_date"],
                        "checked_at": r["checked_at"],
                    },
                    "approved_uses": uses,
                }
            )
    return {"products": products, "count": len(products)}


@app.get("/api/kb-status", tags=["Library"])
def get_kb_status():
    """Return official CIB&RC (`is_demo = 0`) vs demo (`is_demo = 1`) counts & production strict state."""
    strict = get_settings().production_strict_mode
    with get_db() as conn:
        official_products = conn.execute("SELECT COUNT(*) FROM products WHERE is_demo = 0 AND record_status = 'VERIFIED'").fetchone()[0]
        official_uses = conn.execute(
            "SELECT COUNT(*) FROM approved_uses u JOIN products p ON p.id = u.product_id WHERE p.is_demo = 0 AND u.verification_status = 'VERIFIED'"
        ).fetchone()[0]
        demo_products = conn.execute("SELECT COUNT(*) FROM products WHERE is_demo = 1").fetchone()[0]
        official_sources = [
            dict(r)
            for r in conn.execute(
                "SELECT id, publisher, document_title, document_url, publication_date, checked_at FROM sources WHERE id LIKE 'src-cibrc-official-%' ORDER BY checked_at DESC"
            ).fetchall()
        ]
    return {
        "production_strict_mode": strict,
        "official_verified_products": official_products,
        "official_verified_uses": official_uses,
        "demo_reference_products": demo_products,
        "official_sources": official_sources,
    }


@app.get("/api/product/{product_id}", tags=["Library"])
def get_product_detail(product_id: str):
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT p.*, s.publisher, s.document_title, s.document_url, s.publication_date, s.checked_at, s.document_version
            FROM products p
            JOIN sources s ON s.id = p.source_id
            WHERE p.id = ?
            """,
            (product_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        uses = conn.execute(
            "SELECT * FROM approved_uses WHERE product_id = ?", (product_id,)
        ).fetchall()
        safety = conn.execute(
            "SELECT * FROM safety_information WHERE product_id = ?", (product_id,)
        ).fetchone()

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
        "record_status": row["record_status"],
        "verified_at": row["verified_at"],
        "is_demo": bool(row["is_demo"]),
        "source": {
            "id": row["source_id"],
            "publisher": row["publisher"],
            "document_title": row["document_title"],
            "document_url": row["document_url"],
            "publication_date": row["publication_date"],
            "checked_at": row["checked_at"],
            "document_version": row["document_version"],
        },
        "approved_uses": [
            {
                **dict(u),
                "treated_area_required": bool(u["treated_area_required"]),
                "is_prohibited": bool(u["is_prohibited"]),
            }
            for u in uses
        ],
        "safety_summary": {
            "toxicity_band": safety["toxicity_band"] if safety else "Unknown",
        },
    }


@app.get("/api/safety/{product_id}", tags=["Protection"])
def get_product_safety(product_id: str):
    with get_db() as conn:
        prod = conn.execute("SELECT id, product_name, formulation, is_demo FROM products WHERE id = ?", (product_id,)).fetchone()
        if prod is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

        safe = conn.execute(
            """
            SELECT si.*, s.publisher, s.document_title, s.document_url, s.publication_date, s.checked_at
            FROM safety_information si
            JOIN sources s ON s.id = si.source_id
            WHERE si.product_id = ?
            """,
            (product_id,),
        ).fetchone()

    if safe is None:
        return {
            "product_id": prod["id"],
            "product_name": prod["product_name"],
            "formulation": prod["formulation"],
            "is_demo": bool(prod["is_demo"]),
            "safety_available": False,
            "toxicity_band": "Unknown",
            "message_en": "Product-specific safety & PPE details are not verified in the database. Refer strictly to the physical bottle label.",
            "message_kn": "ಈ ಉತ್ಪನ್ನದ ನಿರ್ದಿಷ್ಟ ಸುರಕ್ಷತಾ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಬಾಟಲಿಯ ಮೇಲಿನ ಲೇಬಲ್ ಸೂಚನೆಗಳನ್ನು ಓದಿ.",
            "emergency_notice_en": "Suspected exposure is a medical emergency. Seek urgent hospital care immediately and carry the bottle label.",
            "emergency_notice_kn": "ವಿಷದ ಸಂಪರ್ಕ ಶಂಕೆ ಇದ್ದರೆ ತಕ್ಷಣ ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಿ ಮತ್ತು ಬಾಟಲಿ ಲೇಬಲ್ ಜೊತೆಗೆ ಕೊಂಡೊಯ್ಯಿರಿ.",
        }

    band_meanings = {
        "Red": {"en": "Extremely Toxic", "kn": "ಅತ್ಯಂತ ವಿಷಕಾರಿ (ಕೆಂಪು)"},
        "Yellow": {"en": "Highly Toxic", "kn": "ಹೆಚ್ಚು ವಿಷಕಾರಿ (ಹಳದಿ)"},
        "Blue": {"en": "Moderately Toxic", "kn": "ಮಧ್ಯಮ ವಿಷಕಾರಿ (ನೀಲಿ)"},
        "Green": {"en": "Slightly Toxic", "kn": "ಕಡಿಮೆ ವಿಷಕಾರಿ (ಹಸಿರು)"},
    }
    band_info = band_meanings.get(safe["toxicity_band"], {"en": "Unknown Toxicity", "kn": "ಅಜ್ಞಾತ"})

    return {
        "product_id": prod["id"],
        "product_name": prod["product_name"],
        "formulation": prod["formulation"],
        "is_demo": bool(prod["is_demo"]),
        "safety_available": True,
        "toxicity_band": safe["toxicity_band"],
        "toxicity_label_en": band_info["en"],
        "toxicity_label_kn": band_info["kn"],
        "label_warnings": json.loads(safe["label_warnings_json"]),
        "label_warnings_kn": json.loads(safe["label_warnings_kn_json"]),
        "ppe": json.loads(safe["ppe_json"]),
        "ppe_kn": json.loads(safe["ppe_kn_json"]),
        "precautions": json.loads(safe["precautions_json"]),
        "precautions_kn": json.loads(safe["precautions_kn_json"]),
        "first_aid": json.loads(safe["first_aid_json"]),
        "first_aid_kn": json.loads(safe["first_aid_kn_json"]),
        "emergency_notice_en": "If poisoning or exposure is suspected, seek urgent medical assistance immediately. This app is NOT a substitute for emergency medical care.",
        "emergency_notice_kn": "ವಿಷಬಾಧೆ ಶಂಕೆ ಇದ್ದರೆ ತಕ್ಷಣ ವೈದ್ಯಕೀಯ ಸಹಾಯ ಪಡೆಯಿರಿ. ಈ ಆ್ಯಪ್ ತುರ್ತು ವೈದ್ಯಕೀಯ ಚಿಕಿತ್ಸೆಗೆ ಪರ್ಯಾಯವಲ್ಲ.",
        "verified_at": safe["verified_at"],
        "source": {
            "id": safe["source_id"],
            "publisher": safe["publisher"],
            "document_title": safe["document_title"],
            "document_url": safe["document_url"],
            "publication_date": safe["publication_date"],
            "checked_at": safe["checked_at"],
        },
    }


@app.post("/api/spray-records", status_code=status.HTTP_201_CREATED, tags=["Spray Records"])
def post_spray_record(req: SprayRecordCreateRequest):
    with get_db() as conn:
        record = create_spray_record(conn, req)
    return record


@app.get("/api/spray-records", tags=["Spray Records"])
def get_spray_records_route(
    include_demo: bool = Query(default=True),
    only_demo: Optional[bool] = Query(default=None),
):
    with get_db() as conn:
        records = list_spray_records(conn, include_demo=include_demo, only_demo=only_demo)
    return {"records": records, "count": len(records)}


@app.get("/api/harvest-reminders", tags=["Spray Records"])
def get_harvest_reminders_route(
    include_demo: bool = Query(default=True),
    only_demo: Optional[bool] = Query(default=None),
):
    with get_db() as conn:
        return calculate_harvest_reminders(conn, include_demo=include_demo, only_demo=only_demo)


@app.get("/api/spray-passport/{record_id}", tags=["Spray Records"])
def get_spray_passport_route(record_id: str):
    with get_db() as conn:
        passport = get_spray_passport(conn, record_id)
    if passport is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Spray passport record not found.")
    return passport


@app.post("/api/voice/understand", tags=["Voice"])
async def voice_understand(request: Request, req: VoiceUnderstandRequest):
    check_rate_limit(request)
    return await understand_and_answer_farmer_utterance(
        transcript=req.transcript,
        language=req.language,
        confirmed=req.confirmed_selection,
        context=req.context,
    )


@app.post("/api/voice/stt", tags=["Voice"])
async def voice_stt(
    request: Request,
    audio: UploadFile = File(...),
    language: str = Form(default="kn"),
):
    check_rate_limit(request)
    cfg = get_settings()
    audio_bytes = await audio.read()
    if not audio_bytes or len(audio_bytes) > cfg.krishikavach_max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio file is empty or exceeds maximum upload size.",
        )
    stt = await transcribe_speech(
        audio_bytes=audio_bytes,
        filename=audio.filename or "voice.webm",
        content_type=audio.content_type or "audio/webm",
        language="kn" if language == "kn" else "en",
    )
    if not stt.get("transcript"):
        return {
            **stt,
            "understanding": None,
            "message_en": "Could not transcribe audio. Please use tap buttons or type your query.",
            "message_kn": "ಧ್ವನಿಯನ್ನು ಪಠ್ಯಕ್ಕೆ ಪರಿವರ್ತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಬಟನ್‌ಗಳು ಅಥವಾ ಟೈಪಿಂಗ್ ಬಳಸಿ.",
        }
    understanding = await understand_and_answer_farmer_utterance(
        transcript=stt["transcript"],
        language="kn" if language == "kn" else "en",
        confirmed=False,
    )
    return {
        **stt,
        "understanding": understanding,
    }


@app.post("/api/voice/tts", tags=["Voice"])
async def voice_tts(req: VoiceTTSRequest):
    return await synthesize_speech(req.text, language=req.language)


@app.get("/api/offline-bundle", tags=["Offline"])
def get_offline_bundle():
    """Return verified products, approved uses, safety & sources with sync timestamp for local caching."""
    synced_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    strict = get_settings().production_strict_mode
    prod_where = " WHERE is_demo = 0" if strict else ""
    rel_where = " WHERE product_id IN (SELECT id FROM products WHERE is_demo = 0)" if strict else ""
    with get_db() as conn:
        sources = [dict(r) for r in conn.execute("SELECT * FROM sources").fetchall()]
        products = [
            {
                "id": r["id"],
                "product_name": r["product_name"],
                "brand_names": json.loads(r["brand_names_json"]),
                "formulation": r["formulation"],
                "active_ingredients": json.loads(r["active_ingredients_json"]),
                "concentration": r["concentration"],
                "calibrated_cap_ml": r["calibrated_cap_ml"],
                "record_status": r["record_status"],
                "verified_at": r["verified_at"],
                "source_id": r["source_id"],
                "is_demo": bool(r["is_demo"]),
            }
            for r in conn.execute(f"SELECT * FROM products{prod_where}").fetchall()
        ]
        approved_uses = [
            {
                **dict(u),
                "treated_area_required": bool(u["treated_area_required"]),
                "is_prohibited": bool(u["is_prohibited"]),
            }
            for u in conn.execute(f"SELECT * FROM approved_uses{rel_where}").fetchall()
        ]
        safety = [
            {
                "product_id": s["product_id"],
                "toxicity_band": s["toxicity_band"],
                "label_warnings": json.loads(s["label_warnings_json"]),
                "label_warnings_kn": json.loads(s["label_warnings_kn_json"]),
                "ppe": json.loads(s["ppe_json"]),
                "ppe_kn": json.loads(s["ppe_kn_json"]),
                "precautions": json.loads(s["precautions_json"]),
                "precautions_kn": json.loads(s["precautions_kn_json"]),
                "first_aid": json.loads(s["first_aid_json"]),
                "first_aid_kn": json.loads(s["first_aid_kn_json"]),
                "verified_at": s["verified_at"],
            }
            for s in conn.execute(f"SELECT * FROM safety_information{rel_where}").fetchall()
        ]

    return {
        "synced_at": synced_at,
        "max_cache_age_days": 30,
        "sources": sources,
        "products": products,
        "approved_uses": approved_uses,
        "safety_information": safety,
    }


@app.post("/api/demo/reset", tags=["Demo"])
def reset_demo_mode():
    with get_db() as conn:
        stats = seed_demo_data(conn, reset_demo=True)
    return {
        "status": "reset_complete",
        "message": "Demonstration dataset and demo spray records reset cleanly. Live farmer records were preserved.",
        **stats,
    }


# ---------------- ADMIN ENDPOINTS (Protected) ----------------

@app.get("/api/admin/sources", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_list_sources():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM sources ORDER BY checked_at DESC").fetchall()
    return {"sources": [dict(r) for r in rows]}


@app.post("/api/admin/sources", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_create_source(req: AdminSourceCreateRequest):
    source_id = f"src-{uuid.uuid4().hex[:8]}"
    checked_at = datetime.now(timezone.utc).date().isoformat()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO sources (id, publisher, document_title, document_url, publication_date, checked_at, document_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (source_id, req.publisher, req.document_title, req.document_url, req.publication_date, checked_at, req.document_version),
        )
        row = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
    return dict(row)


@app.post("/api/admin/products", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_create_product(req: AdminProductCreateRequest):
    product_id = f"prod-{uuid.uuid4().hex[:8]}"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today_iso = datetime.now(timezone.utc).date().isoformat()

    with get_db() as conn:
        src = conn.execute("SELECT id FROM sources WHERE id = ?", (req.source_id,)).fetchone()
        if src is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Referenced source_id does not exist.")
        conn.execute(
            """
            INSERT INTO products
            (id, product_name, brand_names_json, formulation, active_ingredients_json, concentration,
             manufacturer, registration_information, calibrated_cap_ml, source_id, verified_at,
             record_status, is_demo, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                product_id,
                req.product_name,
                json.dumps(req.brand_names),
                req.formulation,
                json.dumps(req.active_ingredients),
                req.concentration,
                req.manufacturer,
                req.registration_information,
                req.calibrated_cap_ml,
                req.source_id,
                today_iso,
                req.record_status,
                1 if req.is_demo else 0,
                now_iso,
                now_iso,
            ),
        )
    return {"id": product_id, "status": "created", "verified_at": today_iso}


@app.patch("/api/admin/products/{product_id}", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_update_product(product_id: str, req: AdminProductUpdateRequest):
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if existing is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

        updates: dict[str, object] = {"updated_at": now_iso}
        for field in (
            "product_name",
            "formulation",
            "concentration",
            "manufacturer",
            "registration_information",
            "calibrated_cap_ml",
            "record_status",
            "verified_at",
        ):
            val = getattr(req, field)
            if val is not None:
                updates[field] = val

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(
            f"UPDATE products SET {set_clause} WHERE id = ?",
            [*updates.values(), product_id],
        )
    return {"id": product_id, "status": "updated", "updated_fields": list(updates.keys())}


@app.get("/api/weather-advisory", tags=["Weather"])
async def weather_advisory(
    district: str = Query(default="Bengaluru"),
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lon: Optional[float] = Query(default=None, ge=-180, le=180),
):
    """Live 6-hour rain & wind drift advisory from Open-Meteo."""
    return await get_spray_weather_advisory(district=district, lat=lat, lon=lon)


@app.post("/api/web-lookup", tags=["Scan & AI"])
async def web_lookup(request: Request, req: WebLookupRequest):
    """Search official Indian agricultural/CIB&RC web references (unverified)."""
    check_rate_limit(request)
    return await web_lookup_unverified_reference(
        product_name=req.product_name,
        formulation=req.formulation,
        crop=req.crop,
        pest=req.pest,
    )


@app.post("/api/web-verify-direct", tags=["Verification"])
async def web_verify_direct(request: Request, req: VerifyUseRequest):
    """Verify an unknown or niche crop/pesticide directly against official live web sources (no Admin queue required)."""
    check_rate_limit(request)
    if not req.farmer_confirmed_product:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Farmer confirmation of product and formulation is required first.",
        )

    with get_db() as conn:
        initial = verify_pesticide_use(conn, req)
        if initial.decision in (VerificationDecision.GREEN, VerificationDecision.RED):
            return {
                "verification": initial.model_dump(),
                "web_evidence": None,
                "auto_saved": False,
                "resolved_product_id": (initial.matched_product or {}).get("id") or req.product_id,
            }

    evidence = await web_extract_structured_evidence(
        product_name=req.product_name,
        formulation=req.formulation,
        crop=req.crop,
        pest=req.pest,
    )

    if not evidence.get("can_auto_verify"):
        return {
            "verification": initial.model_dump(),
            "web_evidence": {
                "summary_en": evidence.get("summary_en"),
                "summary_kn": evidence.get("summary_kn") or evidence.get("summary_en"),
                "sources": evidence.get("sources", []),
                "status": evidence.get("status", "UNCERTAIN"),
            },
            "auto_saved": False,
            "resolved_product_id": req.product_id,
        }

    parsed = evidence["parsed"]
    top_src = (evidence.get("sources") or [{}])[0]
    today_iso = datetime.now(timezone.utc).date().isoformat()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with get_db() as conn:
        source_id = f"src-web-{uuid.uuid4().hex[:8]}"
        conn.execute(
            """
            INSERT INTO sources
            (id, publisher, document_title, document_url, publication_date, checked_at, document_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                source_id,
                f"Live Official Web Reference ({(top_src.get('title') or 'Web Source')[:60]})",
                top_src.get("title") or f"Web Reference: {req.product_name} on {req.crop}",
                top_src.get("url") or "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides",
                today_iso,
                today_iso,
                "WEB-GROUNDED",
            ),
        )

        # Reuse matched DB product if only the crop/pest was missing; otherwise insert a new source-cited product
        product_id = (initial.matched_product or {}).get("id") or req.product_id
        if not product_id:
            existing = find_product_candidates(conn, req.product_name)
            exact = [c for c in existing if c["formulation"].strip().lower() == req.formulation.strip().lower()]
            if exact:
                product_id = exact[0]["id"]

        if not product_id:
            product_id = f"prod-web-{uuid.uuid4().hex[:8]}"
            canonical_name = (parsed.get("canonical_product_name") or req.product_name).strip()
            actives = parsed.get("active_ingredients") or ([req.active_ingredient] if req.active_ingredient else [canonical_name])
            brand_list = list({req.product_name.strip(), canonical_name})
            conn.execute(
                """
                INSERT INTO products
                (id, product_name, brand_names_json, formulation, active_ingredients_json, concentration,
                 manufacturer, registration_information, calibrated_cap_ml, source_id, verified_at,
                 record_status, is_demo, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'VERIFIED', 0, ?, ?)
                """,
                (
                    product_id,
                    canonical_name,
                    json.dumps(brand_list),
                    req.formulation,
                    json.dumps(actives),
                    req.concentration or req.formulation,
                    "Official Web Reference",
                    "Web-Grounded Agricultural Reference",
                    None,
                    source_id,
                    today_iso,
                    now_iso,
                    now_iso,
                ),
            )
            band = parsed.get("toxicity_band") or "Unknown"
            if band not in {"Red", "Yellow", "Blue", "Green", "Unknown"}:
                band = "Unknown"
            ppe_list = parsed.get("ppe") or []
            prec_list = parsed.get("precautions") or []
            fa_list = parsed.get("first_aid") or []
            conn.execute(
                """
                INSERT INTO safety_information
                (id, product_id, toxicity_band, label_warnings_json, label_warnings_kn_json,
                 ppe_json, ppe_kn_json, precautions_json, precautions_kn_json,
                 first_aid_json, first_aid_kn_json, source_id, verified_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"safe-{uuid.uuid4().hex[:8]}",
                    product_id,
                    band,
                    json.dumps([f"Verified from web source ({top_src.get('title', 'Official Reference')})."]),
                    json.dumps(["ಅಧಿಕೃತ ವೆಬ್ ದಾಖಲೆಯಿಂದ ಪಡೆದ ಮಾಹಿತಿ."], ensure_ascii=False),
                    json.dumps(ppe_list),
                    json.dumps(ppe_list, ensure_ascii=False),
                    json.dumps(prec_list),
                    json.dumps(prec_list, ensure_ascii=False),
                    json.dumps(fa_list),
                    json.dumps(fa_list, ensure_ascii=False),
                    source_id,
                    today_iso,
                ),
            )
        else:
            # Ensure matched product freshness & status stay current if reusing
            conn.execute("UPDATE products SET verified_at = ? WHERE id = ?", (today_iso, product_id))

        is_prohib = 1 if parsed.get("status") == "PROHIBITED" else 0
        use_id = f"use-web-{uuid.uuid4().hex[:8]}"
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
                product_id,
                req.crop.strip(),
                req.crop.strip(),
                req.pest.strip(),
                req.pest.strip(),
                None if is_prohib else parsed.get("dosage_value"),
                None if is_prohib else parsed.get("dosage_unit"),
                500.0,
                1 if (parsed.get("dosage_unit") or "").endswith("/ha") else 0,
                parsed.get("application_conditions_en") or "Follow official label and safety precautions.",
                parsed.get("application_conditions_kn") or "ಅಧಿಕೃತ ಬಾಟಲಿ ಲೇಬಲ್ ಸೂಚನೆಗಳನ್ನು ಪಾಲಿಸಿ.",
                None if is_prohib else parsed.get("phi_days"),
                is_prohib,
                parsed.get("prohibition_reason_en") if is_prohib else None,
                parsed.get("prohibition_reason_kn") if is_prohib else None,
                source_id,
                today_iso,
            ),
        )

        final_req = req.model_copy(update={"product_id": product_id})
        final_ver = verify_pesticide_use(conn, final_req)

    return {
        "verification": final_ver.model_dump(),
        "web_evidence": {
            "summary_en": evidence.get("summary_en"),
            "summary_kn": evidence.get("summary_kn") or evidence.get("summary_en"),
            "sources": evidence.get("sources", []),
            "status": evidence.get("status"),
        },
        "auto_saved": True,
        "resolved_product_id": product_id,
    }


@app.post("/api/staging-queue", status_code=status.HTTP_201_CREATED, tags=["Library"])
def submit_to_staging_queue(req: StagingQueueCreateRequest):
    """Queue an unknown/web-researched pesticide for authorised Admin verification."""
    item_id = f"stg-{uuid.uuid4().hex[:8]}"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO pending_verifications
            (id, product_name, formulation, active_ingredients_json, crop, pest, web_summary, source_urls_json, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_ADMIN', ?)
            """,
            (
                item_id,
                req.product_name,
                req.formulation,
                json.dumps(req.active_ingredients),
                req.crop,
                req.pest,
                req.web_summary,
                json.dumps(req.source_urls),
                now_iso,
            ),
        )
    return {"id": item_id, "status": "PENDING_ADMIN", "created_at": now_iso}


@app.get("/api/admin/staging", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_list_staging():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM pending_verifications ORDER BY created_at DESC"
        ).fetchall()
    return {
        "items": [
            {
                "id": r["id"],
                "product_name": r["product_name"],
                "formulation": r["formulation"],
                "active_ingredients": json.loads(r["active_ingredients_json"]),
                "crop": r["crop"],
                "pest": r["pest"],
                "web_summary": r["web_summary"],
                "source_urls": json.loads(r["source_urls_json"]),
                "status": r["status"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    }


@app.post("/api/admin/staging/{item_id}/approve", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_approve_staging(item_id: str):
    """Promote a reviewed staging item into the verified products table."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    today_iso = datetime.now(timezone.utc).date().isoformat()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM pending_verifications WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staging item not found.")

        source_urls = json.loads(row["source_urls_json"])
        src_id = f"src-admin-{uuid.uuid4().hex[:6]}"
        conn.execute(
            """
            INSERT INTO sources (id, publisher, document_title, document_url, publication_date, checked_at, document_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                src_id,
                "Admin Verified Import",
                f"Verified Label Reference: {row['product_name']}",
                source_urls[0] if source_urls else "https://ppqs.gov.in",
                today_iso,
                today_iso,
                "1.0",
            ),
        )
        prod_id = f"prod-{uuid.uuid4().hex[:8]}"
        actives = json.loads(row["active_ingredients_json"]) or [row["product_name"]]
        conn.execute(
            """
            INSERT INTO products
            (id, product_name, brand_names_json, formulation, active_ingredients_json, concentration,
             manufacturer, registration_information, calibrated_cap_ml, source_id, verified_at,
             record_status, is_demo, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, 'VERIFIED', 0, ?, ?)
            """,
            (
                prod_id,
                row["product_name"],
                json.dumps([row["product_name"]]),
                row["formulation"],
                json.dumps(actives),
                row["formulation"],
                "Admin Verified Import",
                "ADMIN-VERIFIED",
                src_id,
                today_iso,
                now_iso,
                now_iso,
            ),
        )
        conn.execute("UPDATE pending_verifications SET status = 'APPROVED' WHERE id = ?", (item_id,))
    return {"status": "approved", "product_id": prod_id, "source_id": src_id}


@app.get("/api/admin/ingest-sample", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_ingest_sample():
    return {"sample_text": SAMPLE_CIBRC_BULLETIN_TEXT}


@app.post("/api/admin/ingest-document", dependencies=[Depends(require_admin)], tags=["Admin"])
async def admin_ingest_document(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    raw_text: Optional[str] = Form(default=None),
):
    """Extract structured pesticide approvals from an uploaded CIB&RC PDF/text leaflet for Admin review."""
    check_rate_limit(request)
    extracted_text = (raw_text or "").strip()
    extractor_used = "pasted-text"

    if file is not None:
        fname = (file.filename or "").lower()
        if not fname.endswith((".pdf", ".txt", ".csv")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported document type. Upload a .pdf, .txt, or .csv file.",
            )
        file_bytes = await file.read()
        if not file_bytes or len(file_bytes) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document is empty or exceeds 10 MB limit.",
            )
        extracted_text, extractor_used = await extract_text_from_upload(file_bytes, file.filename or "doc.pdf")

    if not extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not extract readable text from the document.",
        )

    preview = await parse_regulatory_document(extracted_text)
    return {
        "extractor_used": extractor_used,
        "text_length": len(extracted_text),
        **preview,
    }


@app.post("/api/admin/ingest-commit", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_ingest_commit(req: AdminIngestCommitRequest):
    """Commit Admin-reviewed extracted records into the verified pesticide database."""
    with get_db() as conn:
        return commit_ingested_records(conn, req)


@app.post("/api/admin/sync-cibrc", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_sync_cibrc(
    force_download: bool = Query(default=False),
    max_products_per_category: int = Query(default=150, ge=5, le=400),
):
    """Download and parse official Government of India PPQS CIB&RC PDFs into verified non-demo records."""
    with get_db() as conn:
        return sync_cibrc_to_db(
            conn,
            categories=["insecticides", "fungicides", "herbicides"],
            force_download=force_download,
            max_products_per_category=max_products_per_category,
        )


@app.get("/api/admin/export-postgres", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_export_postgres(include_demo: bool = Query(default=False)):
    """Export PostgreSQL DDL + verified non-demo records as a downloadable .sql script."""
    with get_db() as conn:
        sql_text = generate_postgres_sql(conn, include_demo=include_demo)
    return PlainTextResponse(
        content=sql_text,
        media_type="application/sql",
        headers={"Content-Disposition": 'attachment; filename="krishikavach_postgres.sql"'},
    )


@app.post("/api/admin/backup", dependencies=[Depends(require_admin)], tags=["Admin"])
def admin_backup():
    path = backup_database()
    return {"status": "backup_created", "backup_file": path.name}


# ---------------- KRISHIKAVACH 2.0: LEAF CHECK, TRACEABILITY & R&D ----------------

@app.post("/api/crop-diagnose", tags=["Crop Assist"])
async def crop_diagnose(
    request: Request,
    image: Optional[UploadFile] = File(default=None),
    sample_key: Optional[str] = Form(default=None),
    crop_hint: Optional[str] = Form(default=None),
    symptom_notes: Optional[str] = Form(default=None),
):
    """Assistive leaf/fruit problem check (Chilli & Tomato focus). Never auto-approves pesticides."""
    check_rate_limit(request)
    filename = None
    raw_bytes = None
    content_type = None

    if image is not None:
        filename = image.filename
        content_type = image.content_type
        raw_bytes = await image.read()
        ok, err_msg = validate_uploaded_image(raw_bytes, content_type)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

    return await analyze_crop_problem(
        sample_key=sample_key,
        filename=filename,
        image_bytes=raw_bytes,
        content_type=content_type,
        crop_hint=crop_hint,
        symptom_notes=symptom_notes,
    )


@app.post("/api/crop-compatibility-check", tags=["Crop Assist"])
def crop_compatibility_check(req: TargetCompatibilityCheckRequest):
    """Flag chemical-class mismatches between an identified leaf target category and a scanned pesticide."""
    mismatch = evaluate_target_class_mismatch(
        target_category=req.target_category,
        active_ingredients=req.active_ingredients,
        product_name=req.product_name,
    )
    return {"has_mismatch": mismatch is not None, "alert": mismatch}


@app.post("/api/traceability/check", tags=["Traceability"])
def traceability_check(req: TraceabilityCheckRequest):
    """Run honest 3-layer QR, GS1 & participating [DEMO] manufacturer batch check."""
    return verify_bottle_traceability(
        product_name=req.product_name,
        manufacturer=req.manufacturer,
        registration_information=req.registration_information,
        batch_number=req.batch_number,
        manufacturing_date=req.manufacturing_date,
        expiry_date=req.expiry_date,
        qr_payload=req.qr_payload,
    )


@app.get("/api/rd-validation-info", tags=["System"])
def rd_validation_info():
    """Return KrishiKavach 2.0 datasets, field validation roadmap (Mysuru KVKs), and scorecard targets."""
    return {
        "disease_benchmarks": BENCHMARK_METADATA,
        "traceability_context": REGULATORY_CONTEXT,
        "field_validation_partners": [
            {
                "name": "ICAR JSS Krishi Vigyan Kendra (KVK), Suttur, Mysuru",
                "role": "Primary target for plant-protection specialist feedback, field-photo labelling (100-200 images), and chilli/tomato crop validation.",
                "url": "https://icarjsskvk.org/",
            },
            {
                "name": "JSS Agri Clinic, APMC Yard, Bandipalya, Mysuru",
                "role": "Real farmer problem descriptions, confusion points on bottle labels, and retail spray-advice study.",
                "url": "https://icarjsskvk.org/ag.html",
            },
            {
                "name": "Krishi Vigyan Kendra (KVK), V.C. Farm, Mandya",
                "role": "Additional SAU extension verification and regional Kannada terminology review.",
                "url": "",
            },
        ],
        "scorecard_targets": [
            {"metric": "False GREEN pesticide approvals", "target": "0 in defined verification test set"},
            {"metric": "Dosage calculation arithmetic", "target": "100% unit-tested correctness"},
            {"metric": "Product identity confirmation", "target": "100% farmer tap-confirmation before approval"},
            {"metric": "Uncertain or missing records", "target": "Always returned as YELLOW (never silent GREEN)"},
            {"metric": "Kannada intent recognition", "target": ">= 90% target on held-out farmer queries"},
            {"metric": "Crop disease field proof", "target": "Per-class precision/recall on expert-labelled KVK farm photos"},
        ],
    }


@app.get("/api/soil-districts", tags=["Soil Assist"])
def list_soil_districts():
    """Return Karnataka district presets with coordinates for location-based soil telemetry."""
    return {
        "districts": [
            {"name": name, **meta}
            for name, meta in KARNATAKA_DISTRICTS.items()
        ]
    }


@app.post("/api/soil-analyze", tags=["Soil Assist"])
async def soil_analyze(
    request: Request,
    image: Optional[UploadFile] = File(default=None),
    sample_key: Optional[str] = Form(default=None),
    district: Optional[str] = Form(default="Mysuru"),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    crop: Optional[str] = Form(default=None),
    pest: Optional[str] = Form(default=None),
):
    """Analyze uploaded soil photo + live location telemetry and match verified CIB&RC options with efficiency guidance."""
    check_rate_limit(request)

    filename = None
    raw_bytes = None
    content_type = None
    if image is not None:
        filename = image.filename
        content_type = image.content_type
        raw_bytes = await image.read()
        ok, err_msg = validate_uploaded_image(raw_bytes, content_type)
        if not ok:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)

    dist_meta = KARNATAKA_DISTRICTS.get(district or "Mysuru", KARNATAKA_DISTRICTS["Mysuru"])
    lat = latitude if latitude is not None else dist_meta["lat"]
    lon = longitude if longitude is not None else dist_meta["lon"]

    (visual, vision_provider), telemetry = await asyncio.gather(
        analyze_soil_photo_gemini(raw_bytes, content_type, filename, sample_key),
        fetch_live_soil_and_weather(lat, lon),
    )

    flags = evaluate_soil_efficiency_profile(visual, telemetry)
    with get_db() as conn:
        recommendations = recommend_verified_pesticides_for_soil(conn, crop=crop, pest=pest, soil_flags=flags)

    return {
        "location": {
            "district": district or "Custom GPS",
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "regional_baseline": dist_meta["typical_soil"],
        },
        "visual_assessment": {
            **visual,
            "vision_provider": vision_provider,
        },
        "telemetry": telemetry,
        "efficiency_profile": flags,
        "verified_recommendations": recommendations,
        "scientific_disclaimer_en": (
            "Camera photos assess surface texture/wetness only; geospatial SoilGrids & Open-Meteo telemetry are location estimates, "
            "not a lab NPK test. Only CIB&RC / verified non-prohibited products matching your crop are recommended below."
        ),
        "scientific_disclaimer_kn": (
            "ಫೋಟೋ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ತೇವಾಂಶ ಮತ್ತು ವಿನ್ಯಾಸವನ್ನು ಮಾತ್ರ ತೋರಿಸುತ್ತದೆ; ಸ್ಥಳದ ಡೇಟಾ ಅಂದಾಜು ಮಾಹಿತಿಯಾಗಿದೆ. "
            "ಕೆಳಗೆ ತೋರಿಸಿರುವುದು ಪರಿಶೀಲಿತ CIB&RC ಔಷಧಿಗಳು ಮಾತ್ರ."
        ),
    }
