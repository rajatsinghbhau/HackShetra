# KRISHIKAVACH (ಕೃಷಿಕವಚ) — Full Project Report

**AI-Powered Pesticide-Use Verification and Farmer-Safety Assistant**  
*Scan the bottle. Verify the use. Measure the mix. Protect the farmer. Record the spray.*

> **Core Safety Principle:** **AI reads. Verified data provides evidence. Rules calculate. Uncertainty stops approval.**

---

## 1. Executive Summary & Problem Statement

Indian farmers frequently rely on verbal dealer advice, small English bottle labels, or guesswork when applying pesticides. Misreading formulations, applying prohibited chemicals (such as Monocrotophos on vegetables), mixing incorrect tank dosages, spraying before rain, repeating the same active ingredient across different brand names, or harvesting before the Pre-Harvest Interval (PHI) creates severe health hazards, pest resistance, crop loss, and food-safety risks.

**KrishiKavach** solves this with a Kannada-first, mobile-friendly (360px–430px Android-ready) web application that separates **AI perception** from **deterministic regulatory decision-making**. An LLM never independently declares a pesticide legally approved or invents dosages, PPE, or harvest dates.

---

## 2. System Architecture

```mermaid
flowchart LR
    Farmer["Farmer / Mobile UI (Next.js 15)"] -->|"1. Bottle Photo / Voice"| ScanAPI["AI & OCR Layer (Gemini Vision / Groq / edge-tts)"]
    ScanAPI -->|"Strict JSON Schema"| Confirm["Farmer Product Confirmation"]
    Confirm -->|"Canonical Match + Crop/Pest"| Verify["Deterministic Verification Engine"]
    DB[("Verified SQLite DB + RAG")] --> Verify
    Records[("Spray History")] -->|"Resistance Overlap Check"| Verify
    Weather["Open-Meteo Live Weather"] --> Verify
    Verify -->|"GREEN / RED / YELLOW"| Measure["Deterministic Dosage Calculator"]
    Measure --> Protect["Product-Specific Safety & PPE"]
    Protect --> Record["Spray History, PHI & QR Passport"]
    PDF["CIB&RC PDF / Leaflet"] -->|"Admin Review & Commit"| DB
```

### Technology Stack
- **Frontend:** Next.js 15 (TypeScript), Tailwind CSS, Lucide Icons, `qrcode` (SVG QR generation), PWA `manifest.json`, `Inter` + `Noto Sans Kannada` fonts, responsive 360px mobile UI + Desktop **Judge Presentation Mode**.
- **Backend:** Python FastAPI, Pydantic v2 validation, SQLite (WAL mode, clean ANSI SQL path to PostgreSQL), sliding-window rate limiting, `X-Admin-Token` admin auth, pooled async `httpx` client.
- **AI, OCR & PDF:**
  - **Image OCR:** Google Gemini Vision (`gemini-2.5-flash`) with deterministic fallback.
  - **Structured Text Extraction, Synonym Normalization & Grounded Summaries:** Groq (`qwen/qwen3.8-27b`) via OpenAI-compatible interface.
  - **PDF Auto-Ingestor:** `pypdf` + Groq (and Gemini PDF fallback) for parsing CIB&RC leaflets into Admin-reviewed verified records.
- **Kannada Voice:** `edge-tts` (`kn-IN-SapnaNeural` / `en-IN-NeerjaNeural`, zero API key), Groq `whisper-large-v3-turbo` STT, Browser Web Speech fallback, mandatory farmer tap confirmation.
- **Live Weather:** Open-Meteo 6-hour rain & wind forecast API (zero API key required).

---

## 3. Repository & Module Structure

### Backend (`backend/app/`)
| File | Responsibility |
|---|---|
| `main.py` | FastAPI REST API, CORS, rate limiting, `X-Admin-Token` auth, safe error handling |
| `config.py` | Environment-based settings loaded via `pydantic-settings` (`.env`) |
| `database.py` | SQLite WAL initialization, 7-table schema, backup utility (`backup_database`) |
| `models.py` | Strict Pydantic v2 request/response and extraction schemas |
| `seed_data.py` | Clearly labelled `[DEMO]` sources, 4 demo products, 11 crop/pest rules, 2 demo sprays |
| `verification_engine.py` | Deterministic `GREEN`/`RED`/`YELLOW` engine + Duplicate Active-Ingredient Guard |
| `dosage_calculator.py` | Deterministic `ml/L`, `g/L`, `/tank`, `/ha` calculator + calibrated-cap Smart Measure |
| `spray_service.py` | Spray logs, multi-spray PHI harvest calculator, read-only QR Spray Passport |
| `ai_engine.py` | Gemini Vision OCR, Groq JSON extractor, RAG retrieval, weather advisory, web lookup, voice NLU |
| `voice_service.py` | `edge-tts` Kannada/English synthesis + Groq Whisper STT |
| `ingest_service.py` | CIB&RC PDF/leaflet extraction (`pypdf` + Groq/deterministic fallback) + atomic DB commit |

### Frontend (`frontend/src/`)
| File | Responsibility |
|---|---|
| `context/AppContext.tsx` | Workflow state, Kannada/English toggle, offline cache & sync queue, voice TTS, Demo A–E launcher |
| `components/ShellLayout.tsx` | Mobile header, 4-item bottom nav (elevated `Scan`), Desktop Judge Presentation Mode |
| `components/StepProgressBar.tsx` | Persistent 5-step indicator (`1 Scan → 2 Verify → 3 Measure → 4 Protect → 5 Record`) |
| `components/JudgePresentationPanel.tsx` | Live desktop evidence, AI JSON, and 1-click Scenario A–E presentation deck |
| `components/VoiceDrawer.tsx` | Kannada/English mic (`SpeechRecognition` + `MediaRecorder`), text fallback, tap confirmation |
| `components/screens/*.tsx` | All 10 screens: `HomeScreen`, `ScanScreen`, `ConfirmProductScreen`, `VerifyUseScreen`, `DosageScreen`, `ProtectionScreen`, `HistoryScreen`, `PassportScreen`, `LibraryScreen`, `SettingsScreen` |
| `lib/offline.ts` | Local verified bundle storage, 30-day freshness guard, offline verification & pending queue |

---

## 4. Database Schema (SQLite WAL)

1. **`sources`**: `id`, `publisher`, `document_title`, `document_url`, `publication_date`, `checked_at`, `document_version`.
2. **`products`**: `id`, `product_name`, `brand_names_json`, `formulation`, `active_ingredients_json`, `concentration`, `manufacturer`, `registration_information`, `calibrated_cap_ml`, `source_id`, `verified_at`, `record_status`, `is_demo`.
3. **`approved_uses`**: `id`, `product_id`, `crop`, `crop_kn`, `pest`, `pest_kn`, `dosage_value`, `dosage_unit`, `water_volume_l_per_ha`, `treated_area_required`, `application_conditions`, `phi_days`, `is_prohibited`, `prohibition_reason`, `source_id`, `verification_status`, `verified_at`.
4. **`safety_information`**: `id`, `product_id`, `toxicity_band`, `label_warnings_json`, `ppe_json`, `precautions_json`, `first_aid_json` (+ Kannada `_kn_json` columns), `source_id`, `verified_at`.
5. **`spray_records`**: `id`, `farmer_alias`, `product_id`, `product_name`, `formulation`, `active_ingredient`, `crop`, `pest`, `application_date`, `quantity_value`, `quantity_unit`, `tank_capacity_l`, `phi_days`, `phi_source`, `verification_state`, `earliest_harvest_date`, `is_demo`, `passport_token`.
6. **`scan_sessions`**: `id`, `extracted_json`, `ocr_provider`, `ai_provider`, `created_at`.
7. **`pending_verifications`**: `id`, `product_name`, `formulation`, `active_ingredients_json`, `crop`, `pest`, `web_summary`, `source_urls_json`, `status`, `created_at`.

---

## 5. Core Safety & Functional Features

1. **5-Stage Guided Workflow**: `Scan → Confirm → Verify → Measure → Protect → Record & QR Passport`.
2. **Deterministic Verification (`NO VERIFIED EVIDENCE = NO GREEN APPROVAL`)**:
   - Returns **GREEN** only when product, exact formulation, active ingredient, concentration, crop, pest, dosage, PHI, and record freshness (`<= 180` days DB / `<= 30` days offline cache) all verify cleanly.
   - Returns **RED** on confirmed prohibitions (e.g., Monocrotophos on Vegetables and `S.O. 4294(E)` phase-out; Imidacloprid during flowering Paddy).
   - Returns **YELLOW** on any uncertainty (unknown product, unconfirmed product, formulation mismatch, missing crop/pest record, missing PHI, stale cache, or contradictory sources), explicitly distinguishing missing evidence from legal prohibition.
3. **Dosage Calculator & Smart Measure Assistant**:
   - Supports `ml/L`, `g/L`, `ml/tank`, `g/tank`, `ml/ha`, and `g/ha` separately. Never silently converts `/ha` to `ml/L`.
   - Blocks calculation if not `GREEN` or if formulation is unconfirmed.
   - Enables bottle-cap conversion only when `calibrated_cap_ml` is recorded; otherwise instructs use of a graduated measuring device.
4. **Spray History, PHI Harvest Reminders & QR Spray Passport**:
   - Across multiple sprays on a crop, computes the **latest** applicable earliest-harvest date.
   - **Withholds any definitive harvest date** if any relevant spray record is missing verified PHI.
   - Generates a privacy-conscious QR Spray Passport stating: *"This is a spray-history record, not a laboratory pesticide-residue certificate."*
5. **Agronomic Intelligence & Regulatory Ingestion**:
   - **Live Spray-Weather Guard:** Open-Meteo 6-hour rain (`>= 50%`) and wind (`>= 15 km/h`) advisories for 10 Karnataka districts or browser GPS.
   - **Duplicate Active-Ingredient & Resistance Guard:** Alerts if the same active ingredient was sprayed on the same crop within 14 days (even under another brand name).
   - **Official CIB&RC PDF / Leaflet Auto-Ingestor:** Extracts structured products, crops, pests, dosages, PHI, and PPE from `.pdf`/`.txt`/`.csv` documents for Admin review and atomic DB commit.
   - **Live Web Reference Lookup + Staging Queue:** Searches official references (`ppqs.gov.in`) for unknown `YELLOW` products and queues them for 1-click Admin verification.

---

## 6. REST API Summary

- **System & Offline:** `GET /api/health`, `GET /api/offline-bundle`, `POST /api/demo/reset`
- **Scan, AI & Weather:** `POST /api/scan`, `POST /api/ai/quick-verify`, `POST /api/ai/run-test-suite`, `POST /api/web-lookup`, `GET /api/weather-advisory`
- **Verification & Dosage:** `POST /api/confirm-product`, `POST /api/verify-use`, `POST /api/calculate-dose`
- **Library, Safety & Records:** `GET /api/products`, `GET /api/product/{id}`, `GET /api/safety/{id}`, `POST /api/spray-records`, `GET /api/spray-records`, `GET /api/harvest-reminders`, `GET /api/spray-passport/{id}`, `POST /api/staging-queue`
- **Voice:** `POST /api/voice/understand`, `POST /api/voice/stt`, `POST /api/voice/tts`
- **Admin (`X-Admin-Token`):** `GET/POST /api/admin/sources`, `POST/PATCH /api/admin/products`, `GET /api/admin/staging`, `POST /api/admin/staging/{id}/approve`, `GET /api/admin/ingest-sample`, `POST /api/admin/ingest-document`, `POST /api/admin/ingest-commit`, `POST /api/admin/backup`

---

## 7. Verification, Testing & Demo Assets

- **Backend Automated Suite (`pytest backend/tests -v`):** **18 passed, 0 failed** in `3.42s` (covering Green/Red/Yellow rules, formulation mismatch, stale DB/offline cache, contradictory sources, missing PHI, dosage & `/ha` math, multi-spray harvest logic, Kannada voice confirmation gating, upload security, admin auth, demo reset isolation, resistance guard, staging queue, and PDF ingestion commit).
- **Frontend Build & Tests (`frontend/`):** `npm run build` (`Next.js 15.5.29`, `48 kB` route bundle, TypeScript & lint clean, `4/4` static pages) and `npm test` (**1 passed, 0 failed**).
- **Demo Assets (`demo_images/`):** 8 bottle label PNGs (`1_coragen...` through `8_actara...`) covering Scenarios A–E, resistance guard, and unverified web lookup, plus [sample_cibrc_bulletin.pdf](file:///c:/Users/rajat/OneDrive/Desktop/HackShetra/demo_images/sample_cibrc_bulletin.pdf) (2,008 chars, 3 products, 6 crop uses).

---

## 8. Honest Limitations & Scope Exclusions

- Pre-loaded knowledge base uses **4 clearly labelled `[DEMO]` products** until an authorised administrator imports official records via Admin Tools / PDF Auto-Ingestor.
- OCR/Vision scanning does **not** detect counterfeit bottles or verify chemical purity.
- Meeting a Pre-Harvest Interval (PHI) is a waiting-period guideline and does **not** guarantee produce is laboratory residue-free.
- **Excluded Features:** Emergency 108 Doctor Modal Card (#3), WhatsApp Share & Auto-Pitch Audio (#5), Dual-Scan Leaf Disease Photo Cross-Check, Hands-Free One-Turn Voice Co-Pilot, Automatic Expired-Bottle/Flowering/Tank-Mix gates, Bhashini/Sarvam cloud speech APIs, and production PostgreSQL deployment.
