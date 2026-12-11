"""Comprehensive automated tests for KrishiKavach backend safety, rules, and APIs."""

from __future__ import annotations

import io
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai_engine import understand_farmer_utterance
from app.config import get_settings
from app.database import get_db, init_db
from app.dosage_calculator import calculate_verified_dosage
from app.main import app
from app.models import (
    CalculateDoseRequest,
    SprayRecordCreateRequest,
    VerificationDecision,
    VerifyUseRequest,
)
from app.seed_data import seed_demo_data
from app.spray_service import calculate_harvest_reminders, create_spray_record
from app.verification_engine import verify_pesticide_use


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_krishi.db"
    monkeypatch.setenv("KRISHIKAVACH_DB_PATH", str(db_file))
    monkeypatch.setenv("KRISHIKAVACH_ADMIN_TOKEN", "test-secret-token")
    get_settings.cache_clear()
    init_db(str(db_file))
    with get_db(str(db_file)) as conn:
        seed_demo_data(conn, reset_demo=False)
    yield str(db_file)
    get_settings.cache_clear()


def test_exact_match_green(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="18.5% SC",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.GREEN
    assert res.matched_approved_use is not None
    assert res.matched_approved_use["dosage_value"] == 0.3
    assert res.supporting_source is not None


def test_formulation_mismatch_returns_yellow(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="35% WG",  # Mismatched formulation
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW
    assert "matching_formulation" in res.missing_information


def test_unconfirmed_product_blocks_green(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="18.5% SC",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=False,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW


def test_unsupported_missing_crop_pest_returns_yellow_not_red(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="18.5% SC",
                crop="Banana",
                pest="Aphids",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW
    assert res.is_confirmed_prohibition is False
    assert "not necessarily a confirmed legal prohibition" in res.reason_en


def test_prohibited_use_returns_red_with_reason(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-monocrotophos",
                product_name="Monocrotophos 36% SL",
                formulation="36% SL",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
        res_cotton = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-monocrotophos",
                product_name="Monocrotophos 36% SL",
                formulation="36% SL",
                crop="Cotton",
                pest="Aphids and Jassids",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.RED
    assert res.is_confirmed_prohibition is True
    assert "PROHIBITED" in res.reason_en
    assert res_cotton.decision == VerificationDecision.RED
    assert res_cotton.is_confirmed_prohibition is True
    assert "4294(E)" in res_cotton.reason_en


def test_unknown_product_returns_yellow(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_name="Mystery Spray X",
                formulation="50% EC",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW


def test_stale_database_record_blocks_green(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="18.5% SC",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
            ),
            today=date(2027, 10, 1),  # > 180 days since 2026-12-01
            max_db_age_days=180,
        )
    assert res.decision == VerificationDecision.YELLOW


def test_stale_offline_cache_blocks_green(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="18.5% SC",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
                is_offline_cache=True,
                cache_synced_at="2026-09-01",
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW


def test_contradictory_records_return_yellow(isolated_db):
    with get_db(isolated_db) as conn:
        conn.execute(
            """
            INSERT INTO approved_uses
            (id, product_id, crop, crop_kn, pest, pest_kn, dosage_value, dosage_unit,
             water_volume_l_per_ha, treated_area_required, application_conditions,
             application_conditions_kn, phi_days, is_prohibited, prohibition_reason,
             prohibition_reason_kn, source_id, verification_status, verified_at)
            VALUES ('use-conflict', 'demo-prod-coragen', 'Tomato', 'ಟೊಮೆಟೊ', 'Fruit Borer',
                    'ಕಾಯಿ ಕೊರೆಯುವ ಹುಳು', 1.5, 'ml/L', 500, 0, 'Conflicting', 'Conflicting',
                    10, 0, NULL, NULL, 'src-cibrc-demo-01', 'VERIFIED', '2026-12-01')
            """
        )
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-coragen",
                product_name="Chlorantraniliprole 18.5% SC",
                formulation="18.5% SC",
                crop="Tomato",
                pest="Fruit Borer",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW


def test_missing_phi_withholds_green(isolated_db):
    with get_db(isolated_db) as conn:
        res = verify_pesticide_use(
            conn,
            VerifyUseRequest(
                product_id="demo-prod-mancozeb",
                product_name="Mancozeb 75% WP",
                formulation="75% WP",
                crop="Tomato",
                pest="Early Blight",
                farmer_confirmed_product=True,
            ),
            today=date(2026, 12, 10),
        )
    assert res.decision == VerificationDecision.YELLOW
    assert "pre_harvest_interval (PHI)" in res.missing_information


def test_dosage_calculations_and_smart_measure(isolated_db):
    with get_db(isolated_db) as conn:
        # Scenario D: ml/L with calibrated cap
        res = calculate_verified_dosage(
            conn,
            CalculateDoseRequest(
                product_id="demo-prod-coragen",
                approved_use_id="use-coragen-tomato-borer",
                verification_decision=VerificationDecision.GREEN,
                formulation_confirmed=True,
                tank_capacity_l=15.0,
                tank_count=2,
            ),
        )
        assert res.allowed is True
        assert res.final_quantity == 4.5
        assert res.final_unit == "ml"
        assert res.total_all_tanks_quantity == 9.0
        assert res.smart_measure["calibrated_cap_available"] is True
        assert res.smart_measure["caps_per_tank"] == 0.45

        # g/L without calibrated cap -> graduated measuring device recommended
        res_g = calculate_verified_dosage(
            conn,
            CalculateDoseRequest(
                product_id="demo-prod-mancozeb",
                approved_use_id="use-mancozeb-potato-blight",
                verification_decision=VerificationDecision.GREEN,
                formulation_confirmed=True,
                tank_capacity_l=15.0,
            ),
        )
        assert res_g.allowed is True
        assert res_g.final_quantity == 30.0
        assert res_g.final_unit == "g"
        assert res_g.smart_measure["calibrated_cap_available"] is False


def test_per_hectare_requires_area_and_water_never_silent_ml_per_l(isolated_db):
    with get_db(isolated_db) as conn:
        blocked = calculate_verified_dosage(
            conn,
            CalculateDoseRequest(
                product_id="demo-prod-coragen",
                approved_use_id="use-coragen-paddy-stem-borer",
                verification_decision=VerificationDecision.GREEN,
                formulation_confirmed=True,
                tank_capacity_l=15.0,
                treated_area_ha=None,
            ),
        )
        assert blocked.allowed is False
        assert blocked.error_code == "MISSING_HECTARE_INPUTS"

        allowed = calculate_verified_dosage(
            conn,
            CalculateDoseRequest(
                product_id="demo-prod-coragen",
                approved_use_id="use-coragen-paddy-stem-borer",
                verification_decision=VerificationDecision.GREEN,
                formulation_confirmed=True,
                tank_capacity_l=15.0,
                treated_area_ha=2.0,
                water_volume_l_per_ha=500.0,
            ),
        )
        assert allowed.allowed is True
        assert allowed.total_all_tanks_quantity == 300.0
        assert allowed.final_quantity == 4.5


def test_dosage_blocked_when_not_green_or_incompatible_unit(isolated_db):
    with get_db(isolated_db) as conn:
        blocked = calculate_verified_dosage(
            conn,
            CalculateDoseRequest(
                product_id="demo-prod-coragen",
                approved_use_id="use-coragen-tomato-borer",
                verification_decision=VerificationDecision.YELLOW,
                formulation_confirmed=True,
                tank_capacity_l=15.0,
            ),
        )
        assert blocked.allowed is False
        assert blocked.error_code == "USE_NOT_VERIFIED"

        conn.execute(
            "UPDATE approved_uses SET dosage_unit = 'drops/bucket' WHERE id = 'use-coragen-tomato-borer'"
        )
        incompat = calculate_verified_dosage(
            conn,
            CalculateDoseRequest(
                product_id="demo-prod-coragen",
                approved_use_id="use-coragen-tomato-borer",
                verification_decision=VerificationDecision.GREEN,
                formulation_confirmed=True,
                tank_capacity_l=15.0,
            ),
        )
        assert incompat.allowed is False
        assert incompat.error_code == "INCOMPATIBLE_UNIT"


def test_multiple_sprays_harvest_date_and_missing_phi(isolated_db):
    with get_db(isolated_db) as conn:
        # Clear demo spray records to isolate test
        conn.execute("DELETE FROM spray_records")
        create_spray_record(
            conn,
            SprayRecordCreateRequest(
                product_name="Product A",
                formulation="18.5% SC",
                active_ingredient="Chlorantraniliprole",
                crop="Chilli",
                pest="Fruit Borer",
                application_date="2026-12-10",
                quantity_value=10,
                quantity_unit="ml",
                phi_days=5,
                verification_state=VerificationDecision.GREEN,
            ),
        )
        create_spray_record(
            conn,
            SprayRecordCreateRequest(
                product_name="Product B",
                formulation="17.8% SL",
                active_ingredient="Imidacloprid",
                crop="Chilli",
                pest="Thrips",
                application_date="2026-12-12",
                quantity_value=12,
                quantity_unit="ml",
                phi_days=7,
                verification_state=VerificationDecision.GREEN,
            ),
        )
        reminders = calculate_harvest_reminders(conn)
        chilli = reminders["reminders"][0]
        assert chilli["status"] == "CALCULATED"
        assert chilli["definitive_harvest_date"] == "2026-12-19"

        # Now add a spray with missing PHI on the same crop -> MUST withhold definitive harvest date!
        create_spray_record(
            conn,
            SprayRecordCreateRequest(
                product_name="Product C",
                formulation="75% WP",
                active_ingredient="Mancozeb",
                crop="Chilli",
                pest="Blight",
                application_date="2026-12-13",
                quantity_value=30,
                quantity_unit="g",
                phi_days=None,
                verification_state=VerificationDecision.YELLOW,
            ),
        )
        reminders_missing = calculate_harvest_reminders(conn)
        chilli_missing = reminders_missing["reminders"][0]
        assert chilli_missing["status"] == "PHI_VERIFICATION_REQUIRED"
        assert chilli_missing["definitive_harvest_date"] is None
        assert len(chilli_missing["records_requiring_verification"]) == 1


def test_kannada_voice_requires_confirmation_never_silent():
    res = understand_farmer_utterance("ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಕೊರಾಜನ್ ಸಿಂಪಡಿಸಬಹುದೇ?", language="kn", confirmed=False)
    assert res["detected_crop"]["en"] == "Tomato"
    assert res["detected_product"] == "Chlorantraniliprole 18.5% SC"
    assert res["requires_confirmation"] is True

    unclear = understand_farmer_utterance("ಹಲೋ ಏನು ಸಮಾಚಾರ", language="kn", confirmed=False)
    assert unclear["detected_crop"] is None
    assert unclear["detected_product"] is None


def test_api_endpoints_security_invalid_ocr_and_demo_reset(isolated_db):
    client = TestClient(app)

    # Invalid image upload must fail with 400
    bad_upload = client.post(
        "/api/scan",
        files={"image": ("bad.jpg", io.BytesIO(b"not-a-real-image"), "image/jpeg")},
    )
    assert bad_upload.status_code == 400

    # Unknown OCR output blocks approval
    unknown_scan = client.post("/api/scan", data={"sample_key": "unknown"})
    assert unknown_scan.status_code == 200
    assert unknown_scan.json()["uncertainty_blocked"] is True

    # Admin auth enforced
    unauth = client.post("/api/admin/backup")
    assert unauth.status_code == 401

    auth_sources = client.get("/api/admin/sources", headers={"X-Admin-Token": "test-secret-token"})
    assert auth_sources.status_code == 200

    # Create a live farmer spray record, then reset demo -> live record MUST survive!
    live_post = client.post(
        "/api/spray-records",
        json={
            "product_id": "demo-prod-coragen",
            "product_name": "Chlorantraniliprole 18.5% SC",
            "formulation": "18.5% SC",
            "active_ingredient": "Chlorantraniliprole",
            "crop": "Tomato",
            "pest": "Fruit Borer",
            "application_date": "2026-12-10",
            "quantity_value": 4.5,
            "quantity_unit": "ml",
            "tank_capacity_l": 15.0,
            "phi_days": 3,
            "verification_state": "GREEN",
            "is_demo": False,
        },
    )
    assert live_post.status_code == 201
    live_id = live_post.json()["id"]

    reset_res = client.post("/api/demo/reset")
    assert reset_res.status_code == 200

    live_list = client.get("/api/spray-records?include_demo=false").json()["records"]
    assert any(r["id"] == live_id for r in live_list)

    # Voice TTS endpoint returns valid response (mock fallback when VOICE_PROVIDER=mock)
    tts_res = client.post("/api/voice/tts", json={"text": "ನಮಸ್ಕಾರ", "language": "kn"})
    assert tts_res.status_code == 200
    assert tts_res.json()["mode"] in ("browser_web_speech_fallback", "edge_tts_mp3")

    # Voice STT rejects empty upload safely
    empty_stt = client.post(
        "/api/voice/stt",
        files={"audio": ("empty.webm", io.BytesIO(b""), "audio/webm")},
        data={"language": "kn"},
    )
    assert empty_stt.status_code == 400


def test_duplicate_active_ingredient_guard_and_staging_queue(isolated_db):
    from app.verification_engine import check_duplicate_active_ingredient

    with get_db(isolated_db) as conn:
        # Demo seed already has Chlorantraniliprole on Tomato on 2026-12-08
        alert = check_duplicate_active_ingredient(
            conn, ["Chlorantraniliprole"], "Tomato", today=date(2026, 12, 11)
        )
        assert alert is not None
        assert alert["triggered"] is True
        assert alert["days_ago"] == 3

        no_alert = check_duplicate_active_ingredient(
            conn, ["Imidacloprid"], "Tomato", today=date(2026, 12, 11)
        )
        assert no_alert is None

    client = TestClient(app)
    stg = client.post(
        "/api/staging-queue",
        json={
            "product_name": "Saaf Demo Fungicide",
            "formulation": "12% + 63% WP",
            "active_ingredients": ["Carbendazim", "Mancozeb"],
            "crop": "Tomato",
            "pest": "Early Blight",
            "web_summary": "Unverified test reference",
            "source_urls": ["https://ppqs.gov.in"],
        },
    )
    assert stg.status_code == 201
    stg_id = stg.json()["id"]

    # Admin auth required to inspect/approve staging
    assert client.get("/api/admin/staging").status_code == 401
    q = client.get("/api/admin/staging", headers={"X-Admin-Token": "test-secret-token"})
    assert q.status_code == 200
    assert any(i["id"] == stg_id for i in q.json()["items"])

    approved = client.post(
        f"/api/admin/staging/{stg_id}/approve",
        headers={"X-Admin-Token": "test-secret-token"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"


def test_admin_pdf_ingest_and_commit(isolated_db):
    client = TestClient(app)
    pdf_path = Path(__file__).resolve().parent.parent.parent / "demo_images" / "sample_cibrc_bulletin.pdf"
    pdf_bytes = pdf_path.read_bytes()

    # Auth required
    unauth = client.post(
        "/api/admin/ingest-document",
        files={"file": ("sample.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert unauth.status_code == 401

    preview_res = client.post(
        "/api/admin/ingest-document",
        headers={"X-Admin-Token": "test-secret-token"},
        files={"file": ("sample_cibrc_bulletin.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert preview_res.status_code == 200
    preview = preview_res.json()
    assert len(preview["products"]) == 3

    commit_res = client.post(
        "/api/admin/ingest-commit",
        headers={"X-Admin-Token": "test-secret-token"},
        json={
            "publisher": preview["publisher"],
            "document_title": preview["document_title"],
            "document_url": preview["document_url"],
            "publication_date": preview["publication_date"],
            "document_version": preview["document_version"],
            "products": preview["products"],
        },
    )
    assert commit_res.status_code == 201
    assert commit_res.json()["products_imported"] == 3
    assert commit_res.json()["approved_uses_imported"] == 6

    # Newly ingested product (Proclaim / Emamectin Benzoate 5% SG) immediately verifies GREEN!
    ver = client.post(
        "/api/verify-use",
        json={
            "product_name": "Proclaim",
            "formulation": "5% SG",
            "crop": "Tomato",
            "pest": "Fruit Borer",
            "farmer_confirmed_product": True,
        },
    )
    assert ver.status_code == 200
    assert ver.json()["decision"] == "GREEN"
    assert ver.json()["matched_approved_use"]["dosage_value"] == 0.4
    assert ver.json()["matched_approved_use"]["dosage_unit"] == "g/L"


def test_crop_disease_assist_and_target_mismatch_guard(isolated_db):
    client = TestClient(app)

    # 1. Chilli Cercospora Leaf Spot demo check
    diag = client.post("/api/crop-diagnose", data={"sample_key": "chilli_cercospora", "crop_hint": "Chilli"})
    assert diag.status_code == 200
    d = diag.json()
    assert d["status"] == "CANDIDATES_FOUND"
    assert d["is_assistive_only"] is True
    assert d["candidates"][0]["canonical_pest_match"] == "Cercospora Leaf Spot"
    assert len(d["confirmation_questions"]) >= 2

    # 2. Fungal Cercospora + Insecticide Coragen triggers target-mismatch warning
    mismatch = client.post(
        "/api/crop-compatibility-check",
        json={
            "target_category": "Fungal",
            "active_ingredients": ["Chlorantraniliprole"],
            "product_name": "Coragen (Chlorantraniliprole 18.5% SC)",
        },
    )
    assert mismatch.status_code == 200
    assert mismatch.json()["has_mismatch"] is True

    # 3. Fungal Cercospora + Mancozeb 75% WP verifies GREEN for Chilli
    ver = client.post(
        "/api/verify-use",
        json={
            "product_id": "demo-prod-mancozeb",
            "product_name": "Mancozeb 75% WP",
            "formulation": "75% WP",
            "crop": "Chilli",
            "pest": "Cercospora Leaf Spot",
            "farmer_confirmed_product": True,
        },
    )
    assert ver.status_code == 200
    assert ver.json()["decision"] == "GREEN"
    assert ver.json()["matched_approved_use"]["phi_days"] == 7

    # 4. Unclear leaf must say UNABLE_TO_IDENTIFY instead of guessing
    unclear = client.post("/api/crop-diagnose", data={"sample_key": "unclear_leaf"})
    assert unclear.status_code == 200
    assert unclear.json()["status"] == "UNABLE_TO_IDENTIFY"
    assert unclear.json()["candidates"] == []

    # 5. Real multipart image upload to /api/crop-diagnose (regression check)
    leaf_img = (Path(__file__).resolve().parent.parent.parent / "demo_images" / "leaf_1_chilli_cercospora.png").read_bytes()
    upload_res = client.post(
        "/api/crop-diagnose",
        data={"crop_hint": "Chilli"},
        files={"image": ("leaf_1_chilli_cercospora.png", io.BytesIO(leaf_img), "image/png")},
    )
    assert upload_res.status_code == 200
    assert upload_res.json()["status"] == "CANDIDATES_FOUND"


def test_qr_batch_traceability_three_layers(isolated_db):
    client = TestClient(app)

    # MATCH against [DEMO] participating manufacturer GS1 QR (and never claim genuine liquid)
    match_res = client.post(
        "/api/traceability/check",
        json={
            "product_name": "Chlorantraniliprole 18.5% SC",
            "manufacturer": "Demo Agro Sciences Pvt Ltd",
            "registration_information": "CIR-DEMO-61204/2009",
            "batch_number": "DEMO-B2026-11",
            "expiry_date": "2028-07-31",
            "qr_payload": "https://demo-mfg.krishikavach.in/01/08901234560012/10/DEMO-B2026-11/21/KK-COR-2026-8841?exp=2028-07",
        },
    )
    assert match_res.status_code == 200
    assert match_res.json()["overall_status"] == "MATCH"
    assert match_res.json()["claims_genuine_liquid"] is False

    # MISMATCH on batch conflict & expired bottle
    mismatch_res = client.post(
        "/api/traceability/check",
        json={
            "product_name": "Chlorantraniliprole 18.5% SC",
            "registration_information": "CIR-DEMO-61204/2009",
            "batch_number": "DEMO-B2026-11",
            "expiry_date": "2024-01",
            "qr_payload": "https://demo-mfg.krishikavach.in/01/08901234560012/10/WRONG-BATCH/21/KK-COR-2026-8841?exp=2028-07",
        },
    )
    assert mismatch_res.status_code == 200
    assert mismatch_res.json()["overall_status"] == "MISMATCH"
    assert mismatch_res.json()["is_expired"] is True

    # UNVERIFIED when QR is missing (must NOT mark bottle 'Fake')
    unverified_res = client.post(
        "/api/traceability/check",
        json={
            "product_name": "Some Local Bottle",
            "registration_information": "CIR-9999",
            "batch_number": "B123",
            "expiry_date": "2028-09",
            "qr_payload": None,
        },
    )
    assert unverified_res.status_code == 200
    assert unverified_res.json()["overall_status"] == "UNVERIFIED"


def test_context_aware_kannada_voice_and_rd_info(isolated_db):
    client = TestClient(app)

    # Dosage question without GREEN verification -> refuses to guess
    no_dose = client.post(
        "/api/voice/understand",
        json={"transcript": "15 ಲೀಟರ್ ಟ್ಯಾಂಕ್‌ಗೆ ಎಷ್ಟು ಹಾಕಬೇಕು?", "language": "kn", "context": {}},
    )
    assert no_dose.status_code == 200
    assert no_dose.json()["intent"] == "ASK_DOSAGE"
    assert "ಹಸಿರು" in no_dose.json()["assistant_answer_kn"]

    # Dosage question WITH verified dosage calculation -> reads exact verified number
    with_dose = client.post(
        "/api/voice/understand",
        json={
            "transcript": "15 ಲೀಟರ್ ಟ್ಯಾಂಕ್‌ಗೆ ಎಷ್ಟು ಹಾಕಬೇಕು?",
            "language": "kn",
            "context": {
                "dosage_result": {
                    "allowed": True,
                    "tank_capacity_l": 15,
                    "final_quantity": 4.5,
                    "final_unit": "ml",
                    "verified_dosage_value": 0.3,
                    "verified_dosage_unit": "ml/L",
                }
            },
        },
    )
    assert with_dose.status_code == 200
    assert "4.5 ml" in with_dose.json()["assistant_answer_kn"]

    rd = client.get("/api/rd-validation-info")
    assert rd.status_code == 200
    assert any("Chilli" in c for c in rd.json()["disease_benchmarks"]["prototype_crops"])

    # Multi-plant crop diagnosis fixtures (Paddy, Cotton) + open custom crop_hint
    paddy = client.post("/api/crop-diagnose", data={"sample_key": "paddy_blast"})
    assert paddy.status_code == 200
    assert paddy.json()["status"] == "CANDIDATES_FOUND"
    assert paddy.json()["crop_guess"] == "Paddy"

    cotton = client.post("/api/crop-diagnose", data={"sample_key": "cotton_aphids"})
    assert cotton.status_code == 200
    assert cotton.json()["crop_guess"] == "Cotton"

    # Expanded library products confirm & verify GREEN cleanly for multi-crop leaf checks
    for prod_name, form, crop, pest in [
        ("BLITOX 50", "50% WP", "Banana", "Black Sigatoka"),
        ("BLITOX 50", "50% WP", "Peach", "Peach Leaf Curl"),
        ("BLITOX 50", "50% WP", "Cucumber", "Downy Mildew"),
        ("RIDOMIL GOLD", "4% + 64% WP", "Potato", "Late Blight"),
        ("SAAF", "12% + 63% WP", "Chilli", "Cercospora Leaf Spot"),
        ("ACTARA", "25% WG", "Paddy", "Brown Planthopper"),
    ]:
        conf = client.post(
            "/api/confirm-product",
            json={"product_name": prod_name, "formulation": form, "farmer_confirmed": True},
        )
        assert conf.status_code == 200
        assert conf.json()["match_status"] == "EXACT_MATCH"
        v = client.post(
            "/api/verify-use",
            json={
                "product_id": conf.json()["matched_product_id"],
                "product_name": prod_name,
                "formulation": form,
                "crop": crop,
                "pest": pest,
                "farmer_confirmed_product": True,
            },
        )
        assert v.status_code == 200
        assert v.json()["decision"] == "GREEN"


def test_direct_web_verify_no_admin_needed(isolated_db, monkeypatch):
    client = TestClient(app)

    # Case 1: Incomplete web evidence stays YELLOW (never fabricates dosage/PHI)
    async def mock_incomplete(*args, **kwargs):
        return {
            "can_auto_verify": False,
            "status": "UNCERTAIN",
            "summary_en": "Dosage not explicitly verified in search snippets.",
            "sources": [{"title": "CIB&RC Portal", "url": "https://ppqs.gov.in"}],
        }

    monkeypatch.setattr("app.main.web_extract_structured_evidence", mock_incomplete)
    r1 = client.post(
        "/api/web-verify-direct",
        json={
            "product_name": "NicheBioSpray",
            "formulation": "10% EC",
            "crop": "Cardamom",
            "pest": "Thrips",
            "farmer_confirmed_product": True,
        },
    )
    assert r1.status_code == 200
    assert r1.json()["auto_saved"] is False
    assert r1.json()["verification"]["decision"] == "YELLOW"

    # Case 2: Grounded official web evidence with explicit dosage + PHI + source URL unlocks GREEN directly without Admin
    async def mock_complete(*args, **kwargs):
        return {
            "can_auto_verify": True,
            "status": "SUPPORTED",
            "summary_en": "Verified Azoxystrobin 23% SC use on Grapes Downy Mildew.",
            "sources": [{"title": "CIB&RC Major Uses PDF", "url": "https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides"}],
            "parsed": {
                "status": "SUPPORTED",
                "canonical_product_name": "Azoxystrobin 23% SC",
                "active_ingredients": ["Azoxystrobin"],
                "toxicity_band": "Green",
                "dosage_value": 1.0,
                "dosage_unit": "ml/L",
                "phi_days": 7,
                "application_conditions_en": "Spray evenly on grape canopy.",
                "application_conditions_kn": "ದ್ರಾಕ್ಷಿ ಎಲೆಗಳಿಗೆ ಸಮವಾಗಿ ಸಿಂಪಡಿಸಿ.",
                "ppe": ["Gloves", "Mask"],
                "precautions": ["Avoid water contamination"],
                "first_aid": ["Wash with clean water"],
            },
        }

    monkeypatch.setattr("app.main.web_extract_structured_evidence", mock_complete)
    r2 = client.post(
        "/api/web-verify-direct",
        json={
            "product_name": "Amistar",
            "formulation": "23% SC",
            "crop": "Grapes",
            "pest": "Downy Mildew",
            "farmer_confirmed_product": True,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["auto_saved"] is True
    assert r2.json()["verification"]["decision"] == "GREEN"
    assert r2.json()["verification"]["matched_approved_use"]["dosage_value"] == 1.0
    assert r2.json()["verification"]["supporting_source"]["document_url"].startswith("https://ppqs.gov.in")


def test_male_avatar_visemes_and_leaf_voice_dialogue(isolated_db):
    from app.voice_service import EDGE_VOICES, word_to_visemes

    assert EDGE_VOICES["kn"] == "kn-IN-GaganNeural"
    assert EDGE_VOICES["en"] == "en-IN-PrabhatNeural"

    vis = word_to_visemes("ನಮಸ್ಕಾರ")
    assert "MBP" in vis and "AA" in vis

    client = TestClient(app)
    res = client.post(
        "/api/voice/understand",
        json={"transcript": "ಈ ಎಲೆಗೆ ಏನಾಗಿದೆ?", "language": "kn", "context": {}},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CHECK_LEAF"
    assert "ಫೋಟೋ ಕಳುಹಿಸಿ" in body["confirmation_prompt_kn"]


def test_open_ended_ai_voice_question_answers_in_kannada(isolated_db, monkeypatch):
    async def mock_groq_qa(*args, **kwargs):
        return {
            "answer_kn": "ಮಳೆ ಬರುವ ಮುನ್ನ ಅಥವಾ ಮಳೆಯಲ್ಲಿ ಔಷಧಿ ಸಿಂಪಡಿಸಬೇಡಿ, ಏಕೆಂದರೆ ಔಷಧಿ ತೊಳೆದು ಹೋಗುತ್ತದೆ.",
            "answer_en": "Do not spray right before or during rain because the spray will wash off.",
            "suggested_intent": "GENERAL_AI_QA",
            "uncertain": False,
        }

    monkeypatch.setattr("app.ai_engine._call_groq_json", mock_groq_qa)
    client = TestClient(app)
    res = client.post(
        "/api/voice/understand",
        json={"transcript": "ಮಳೆ ಬರುವಾಗ ಸಿಂಪಡಿಸಬಹುದೇ?", "language": "kn", "context": {}},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ai_generated"] is True
    assert body["intent"] == "GENERAL_AI_QA"
    assert "ಮಳೆ" in body["confirmation_prompt_kn"]


def test_production_strict_mode_and_postgres_export(isolated_db, monkeypatch):
    from app.cibrc_sync import _parse_dosage_and_water, _parse_phi_days
    from app.pg_export import generate_postgres_sql

    # Verify strict CIB&RC helper parsing never invents missing PHI or percentage conversions
    assert _parse_phi_days("03") == 3
    assert _parse_phi_days("-") is None
    assert _parse_dosage_and_water("0.05%", "500", "EC") == (None, None, 500.0, False)
    assert _parse_dosage_and_water("500 ml", "500-750", "SC") == (500.0, "ml/ha", 500.0, True)

    # Enable strict mode -> demo records (is_demo = 1) must be excluded cleanly
    monkeypatch.setenv("PRODUCTION_STRICT_MODE", "true")
    get_settings.cache_clear()

    client = TestClient(app)
    r_prod = client.get("/api/products")
    assert r_prod.status_code == 200
    assert r_prod.json()["count"] == 0

    r_kb = client.get("/api/kb-status")
    assert r_kb.status_code == 200
    assert r_kb.json()["production_strict_mode"] is True

    # Postgres export requires admin token and omits demo data by default
    r_unauth = client.get("/api/admin/export-postgres")
    assert r_unauth.status_code == 401
    r_sql = client.get("/api/admin/export-postgres", headers={"X-Admin-Token": "test-secret-token"})
    assert r_sql.status_code == 200
    assert "CREATE TABLE IF NOT EXISTS products" in r_sql.text
    assert "demo-prod-coragen" not in r_sql.text

    with get_db(isolated_db) as conn:
        full_sql = generate_postgres_sql(conn, include_demo=True)
        assert "demo-prod-coragen" in full_sql
    get_settings.cache_clear()


def test_soil_photo_location_advisor_and_efficiency_rules(isolated_db, monkeypatch):
    async def mock_live_telemetry(lat: float, lon: float):
        return {
            "weather_available": True,
            "soilgrids_available": True,
            "latitude": lat,
            "longitude": lon,
            "temperature_c": 29.0,
            "humidity_pct": 68,
            "wind_speed_kmh": 9.5,
            "rain_prob_6h": 70,  # high rain risk -> should warn on granular/washout
            "soil_temp_0cm_c": 27.5,
            "soil_moisture_0_1cm": 0.42,  # saturated soil
            "soil_ph_est": 7.9,  # alkaline
            "clay_pct": 41.0,
            "sand_pct": 24.0,
        }

    monkeypatch.setattr("app.main.fetch_live_soil_and_weather", mock_live_telemetry)
    client = TestClient(app)

    r_dist = client.get("/api/soil-districts")
    assert r_dist.status_code == 200
    assert any(d["name"] == "Mysuru" for d in r_dist.json()["districts"])

    # Test waterlogged preset on Tomato -> must flag washout risk & never recommend prohibited Monocrotophos
    res = client.post(
        "/api/soil-analyze",
        data={"sample_key": "waterlogged", "district": "Mysuru", "crop": "Tomato"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["visual_assessment"]["is_soil_image"] is True
    assert body["efficiency_profile"]["is_waterlogged"] is True
    assert body["efficiency_profile"]["high_rain_risk"] is True
    assert any("alkaline" in tip.lower() for tip in body["efficiency_profile"]["tips_en"])
    recs = body["verified_recommendations"]
    assert len(recs) >= 1
    assert all("monocrotophos" not in r["product_name"].lower() for r in recs)

    # Test blurry/unclear soil preset -> must trigger visual uncertainty flag
    res_unclear = client.post(
        "/api/soil-analyze",
        data={"sample_key": "unclear", "district": "Bellary", "crop": "Cotton"},
    )
    assert res_unclear.status_code == 200
    assert res_unclear.json()["visual_assessment"]["is_soil_image"] is False
