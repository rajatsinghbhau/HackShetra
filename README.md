# KrishiKavach (ಕೃಷಿಕವಚ)

**AI-powered Pesticide-Use Verification and Farmer-Safety Assistant**

> **Scan the bottle. Verify the use. Measure the mix. Protect the farmer. Record the spray.**
>
> **Core Principle:** *AI reads. Verified data provides evidence. Rules calculate. Uncertainty stops approval.*

KrishiKavach is a Kannada-first, mobile-friendly (360px-ready) agricultural safety web application designed for Indian farmers. It prevents unsafe or unverified pesticide spraying by separating AI label reading from deterministic rule-based verification. An LLM never independently approves a pesticide or invents dosage, PPE, or harvest waiting periods.

---

## Key Features & 5-Stage Workflow

1. **SCAN (`POST /api/scan`)** — Capture or upload a pesticide bottle photo (with rotate/crop controls) or choose a Demo bottle preset. Extracts structured label fields into a strict JSON schema (`LabelExtractionSchema`) and retrieves matching database candidates via RAG. Missing fields stay `null` or empty.
2. **CONFIRM & VERIFY (`POST /api/confirm-product`, `POST /api/verify-use`)** — Farmer confirms the exact product and formulation. Deterministic engine outputs:
   - **GREEN**: Verified evidence supports exact formulation, crop, pest, dosage, PHI, and freshness.
   - **RED**: Authoritative record confirms the use is prohibited or unsupported.
   - **YELLOW**: Uncertainty (unknown product, formulation mismatch, missing crop/pest record, missing PHI, stale DB/offline cache, or contradictory sources). *Distinguishes missing records from legal prohibitions.*
3. **MEASURE (`POST /api/calculate-dose`)** — Deterministic calculator supporting `ml/L`, `g/L`, `ml/tank`, `g/tank`, `ml/ha`, and `g/ha`. Never silently converts per-hectare dosages into `ml/L`. Includes **Smart Measure Assistant** (uses bottle cap count *only* when calibrated cap capacity is explicitly recorded).
4. **PROTECT (`GET /api/safety/{id}`)** — Displays toxicity colour band (Red / Yellow / Blue / Green), product-specific warnings, PPE checklist, field precautions, verified first aid, and urgent medical emergency notice in simple Kannada and English.
5. **RECORD & SPRAY PASSPORT (`POST /api/spray-records`, `GET /api/harvest-reminders`, `GET /api/spray-passport/{id}`)** — Logs spray applications, calculates the latest earliest-harvest date across multiple sprays using verified PHI (withholding any definitive date if any spray lacks verified PHI), and generates a read-only **QR Spray Passport** with the disclaimer: *"This is a spray-history record, not a laboratory pesticide-residue certificate."*

---

## Project Structure

```
HackShetra/
├── .env.example              # Environment variable template (no hardcoded keys)
├── README.md                 # Setup and usage guide
├── docs/
│   ├── API.md                # REST API reference
│   └── DEPLOYMENT.md         # Production deployment & PostgreSQL migration notes
├── backend/
│   ├── requirements.txt      # FastAPI, Pydantic, Pillow, Pytest
│   ├── app/
│   │   ├── main.py           # FastAPI routes, rate limiting, admin auth
│   │   ├── config.py         # Environment-based settings
│   │   ├── database.py       # SQLite schema, migrations, backup helper
│   │   ├── seed_data.py      # Clearly labelled [DEMO] products, uses & safety
│   │   ├── models.py         # Pydantic schemas
│   │   ├── verification_engine.py  # Deterministic GREEN/RED/YELLOW engine
│   │   ├── dosage_calculator.py    # Deterministic calculator & Smart Measure
│   │   ├── spray_service.py        # Spray history, PHI harvest & QR Passport
│   │   └── ai_engine.py            # OCR/LLM abstraction, RAG, Kannada voice
│   └── tests/
│       └── test_krishikavach.py    # 16 automated safety & API tests
└── frontend/
    ├── package.json
    ├── public/manifest.json  # PWA metadata
    ├── src/
    │   ├── context/AppContext.tsx
    │   ├── lib/              # API client, Kannada/English i18n, offline cache
    │   └── components/       # ShellLayout, VoiceDrawer, and all 10 screens
    └── tests/
        └── offline.test.mjs
```

---

## Beginner-Friendly Local Setup

### Prerequisites
- **Python 3.10+** (tested on Python 3.14)
- **Node.js 18+** and **npm** (tested on Node 24)

### 1. Configure Environment Variables
Copy `.env.example` to `.env` in the project root:
```bash
cp .env.example .env
```
*(No external API keys are needed for Demo / Mock AI mode!)*

### 2. Start the Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# On macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- Interactive Swagger API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/health`

### 3. Start the Frontend (Next.js)
Open a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser (resize to `360px` width or open Chrome DevTools mobile view to preview the Android farmer experience).

---

## Demo Scenarios (A–E)

On the **Farmer Home** screen (with Demo Mode enabled), tap any scenario button:
- **Scenario A (GREEN)**: `Chlorantraniliprole 18.5% SC` (Coragen) on `Tomato` for `Fruit Borer`.
- **Scenario B (RED)**: `Monocrotophos 36% SL` on `Tomato` — prohibited on vegetables.
- **Scenario C (YELLOW)**: Blurry/Unknown bottle — uncertainty blocks approval.
- **Scenario D (DOSE)**: `0.3 ml/L × 15 L tank = 4.5 ml` (`0.45` calibrated caps).
- **Scenario E (MISSING PHI)**: `Mancozeb 75% WP` on `Tomato` — no definitive harvest date shown.

Use **Reset Demo** at any time to restore demo fixtures without deleting live farmer spray records.

---

## Connecting Real AI / OCR / Kannada Voice Providers

Update `.env`:
- **LLM (`AI_PROVIDER=openai_compatible` or `ollama`)**: Point `AI_BASE_URL` to Ollama (`http://localhost:11434/v1`) or an OpenAI-compatible multilingual model endpoint (e.g., Qwen2.5-VL / Llama-3.2 / Sarvam), and set `AI_API_KEY` + `AI_MODEL`.
- **OCR / Voice**: Set `OCR_PROVIDER` / `VOICE_PROVIDER` credentials. Browser Web Speech API (`kn-IN` / `en-IN`) works out of the box on supported browsers with full tap/text fallback if unavailable.

---

## Running Tests

```bash
# Backend safety, verification, dosage, PHI, security & API tests
.\backend\.venv\Scripts\pytest.exe backend\tests -v

# Frontend offline freshness unit tests
cd frontend && npm test
```

## Honest Limitations
- Pre-loaded product records are **demonstration reference records** (`[DEMO]`). Before production field deployment, an authorised agronomist administrator must import and verify official state/CIB&RC label records via the Admin interface.
- OCR/label scanning does **not** detect counterfeit bottles.
- Meeting a Pre-Harvest Interval (PHI) is a waiting-period guideline and **does not guarantee** produce is laboratory residue-free.
