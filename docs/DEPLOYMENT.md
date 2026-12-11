# KrishiKavach Deployment Guide

## 1. Environment Hardening
Before deploying beyond a local hackathon demo:
1. Set a strong `KRISHIKAVACH_ADMIN_TOKEN` (32+ random bytes).
2. Restrict `KRISHIKAVACH_CORS_ORIGINS` to your production frontend origin (HTTPS only).
3. Configure HTTPS reverse proxy (e.g., Nginx, Caddy, or Cloud Run/Render TLS) so camera capture (`navigator.mediaDevices` / `<input capture>`) and PWA features work on Android Chrome.

## 2. Backend Deployment (FastAPI + Uvicorn/Gunicorn)
```bash
pip install -r backend/requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Migrating from SQLite to PostgreSQL
`backend/app/database.py` isolates all SQL connections and uses standard ANSI SQL tables (`sources`, `products`, `approved_uses`, `safety_information`, `spray_records`, `scan_sessions`). To migrate to PostgreSQL:
1. Replace `sqlite3` in `database.py` with `psycopg` (or SQLAlchemy Core).
2. Replace `?` parameter placeholders with `%s`.
3. Provision managed PostgreSQL (e.g., Supabase, Neon, or Cloud SQL) and run automated daily backups.

## 3. Frontend Deployment (Next.js)
```bash
cd frontend
npm ci
NEXT_PUBLIC_API_BASE_URL=https://api.yourdomain.com npm run build
npm start
```
Deployable directly to Vercel, Netlify, or a Docker container.
