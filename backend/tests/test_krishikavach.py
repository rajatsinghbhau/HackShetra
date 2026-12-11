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
