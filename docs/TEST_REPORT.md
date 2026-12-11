# KrishiKavach Test Report

**Target Standards:**
- Zero false GREEN results in the defined test set
- 100% correct dosage arithmetic in unit tests
- No definitive harvest date when required PHI is missing
- No fabricated safety-critical information

---

## 1. Backend Automated Suite (`pytest backend/tests -v`)
**Result:** `16 passed` in `2.08s` (Exit Code 0)

| Test Case | Scope | Status |
|---|---|---|
| `test_exact_match_green` | Exact product, formulation, crop, pest, freshness | PASSED |
| `test_formulation_mismatch_returns_yellow` | Formulation mismatch (`35% WG` vs `18.5% SC`) blocks GREEN | PASSED |
| `test_unconfirmed_product_blocks_green` | Unconfirmed product blocks GREEN approval | PASSED |
| `test_unsupported_missing_crop_pest_returns_yellow_not_red` | Missing crop/pest returns YELLOW and distinguishes from prohibition | PASSED |
| `test_prohibited_use_returns_red_with_reason` | Monocrotophos on Tomato returns RED with exact prohibition reason | PASSED |
| `test_unknown_product_returns_yellow` | Unknown product returns YELLOW | PASSED |
| `test_stale_database_record_blocks_green` | Records older than `max_db_age_days` block GREEN | PASSED |
| `test_stale_offline_cache_blocks_green` | Stale offline cache (>30 days) blocks GREEN | PASSED |
| `test_contradictory_records_return_yellow` | Conflicting approved-use records return YELLOW | PASSED |
| `test_missing_phi_withholds_green` | Missing PHI (`Mancozeb` on `Tomato`) blocks GREEN | PASSED |
| `test_dosage_calculations_and_smart_measure` | `ml/L` & `g/L` math + Smart Measure calibrated cap vs graduated device | PASSED |
| `test_per_hectare_requires_area_and_water_never_silent_ml_per_l` | `ml/ha` requires area + water volume; no silent `ml/L` conversion | PASSED |
| `test_dosage_blocked_when_not_green_or_incompatible_unit` | Blocks dosage on YELLOW or unsupported unit (`drops/bucket`) | PASSED |
| `test_multiple_sprays_harvest_date_and_missing_phi` | Latest earliest-harvest date across sprays; withholds date if any PHI missing | PASSED |
| `test_kannada_voice_requires_confirmation_never_silent` | Kannada utterance detection requires confirmation; handles unclear input | PASSED |
| `test_api_endpoints_security_invalid_ocr_and_demo_reset` | Corrupt upload rejected (400), Admin auth enforced (401/200), Demo reset preserves live records | PASSED |

---

## 2. Frontend Build & Unit Tests (`frontend/`)
- `npm run build` (`next build` — Next.js 15.5.29): **PASSED** (Compiled cleanly, TypeScript & lint checks passed, static pages generated `4/4`)
- `npm test` (`node --test tests/*.test.mjs`): **1 passed, 0 failed** (`offline cache freshness blocks stale caches beyond 30 days`)

---

## 3. Live API Server Smoke Check (`uvicorn app.main:app --port 8000`)
- `GET /api/products`: `200 OK` (`4` seeded demo products)
- `POST /api/verify-use` (Coragen `18.5% SC` on Tomato Fruit Borer): `200 OK` (`GREEN`)
