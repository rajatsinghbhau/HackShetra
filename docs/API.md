# KrishiKavach REST API Documentation

Base URL (local): `http://localhost:8000`
Interactive OpenAPI/Swagger UI: `http://localhost:8000/docs`

## System & Offline Endpoints

### `GET /api/health`
Returns backend status, active AI/OCR/Voice providers, verified product count, and last verification date.

### `GET /api/offline-bundle`
Downloads verified products, approved uses, safety information, and sources along with `synced_at` timestamp and `max_cache_age_days` (30) for offline caching.

## Scan & AI Endpoints (Rate Limited)

### `POST /api/scan`
Multipart form-data accepting:
- `image` (optional file: JPEG/PNG/WEBP, max 5 MB)
- `sample_key` (optional: `coragen`, `imidacloprid`, `monocrotophos`, `mancozeb`, `unknown`)
- `ocr_text` (optional raw text override)

Returns `ScanResponse` with strict `LabelExtractionSchema`, RAG candidates, and uncertainty/counterfeit warnings.

### `POST /api/voice/understand`
JSON body: `{ "transcript": "...", "language": "kn" | "en", "confirmed_selection": false }`
Returns detected intent, product/crop/pest suggestions, and `requires_confirmation: true` so voice errors never silently change selections.

### `POST /api/voice/stt`
Multipart form-data (`audio` file + `language` `"kn"` | `"en"`). Transcribes farmer speech via **Groq Whisper (`whisper-large-v3-turbo`)** and returns `understanding` with `requires_confirmation: true`.

### `POST /api/voice/tts`
JSON body: `{ "text": "...", "language": "kn" | "en" }`. Uses **`edge-tts`** (`kn-IN-SapnaNeural` / `en-IN-NeerjaNeural`) when `VOICE_PROVIDER=edge_tts` (no API key required), or falls back to browser Web Speech.

## Verification & Calculation Endpoints

### `POST /api/confirm-product`
Validates farmer confirmation checkbox and checks exact product + formulation match in the verified database.

### `POST /api/verify-use`
Deterministic verification engine returning `GREEN`, `RED`, or `YELLOW` with exact reason, source citation, source date, database verification date, and missing fields.

### `POST /api/calculate-dose`
Deterministic dosage calculator. Blocks calculation unless `formulation_confirmed === true` and `verification_decision === "GREEN"`. Handles `ml/L`, `g/L`, `ml/tank`, `g/tank`, `ml/ha`, `g/ha` separately and enforces Smart Measure calibrated cap rules.

## Library, Safety & Spray History Endpoints

- `GET /api/products?search=&include_demo=true`
- `GET /api/product/{id}`
- `GET /api/safety/{id}`
- `POST /api/spray-records`
- `GET /api/spray-records?include_demo=true`
- `GET /api/harvest-reminders?include_demo=true`
- `GET /api/spray-passport/{id}`
- `POST /api/demo/reset`

## Admin Endpoints (`X-Admin-Token` header required)

- `GET /api/admin/sources`
- `POST /api/admin/sources`
- `POST /api/admin/products`
- `PATCH /api/admin/products/{id}`
- `POST /api/admin/backup`
