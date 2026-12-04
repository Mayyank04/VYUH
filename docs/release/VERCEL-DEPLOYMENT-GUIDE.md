# VYUH — Vercel & Production Deployment Guide

## 1. Recommended Production Topology
- **Frontend:** Vercel with **Root Directory = `frontend`** (`frontend/vercel.json` builds Next.js 15 with `npm ci` and `npm run build`).
- **Backend:** Persistent Python ASGI host (Render, Railway, Fly.io, or VM) using `backend/Procfile` / `backend/render.yaml` (`uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`).
- **Database:** Managed PostgreSQL (`DATABASE_URL=postgresql+asyncpg://...`). SQLite is **blocked** in `ENVIRONMENT=production`.
- **Evidence Storage:** Durable S3-compatible object storage (`EVIDENCE_STORAGE_BACKEND=s3`, e.g., AWS S3 or Cloudflare R2) with AES-256-GCM encryption applied before upload.

## 2. Exact Deployment Steps
1. **Provision Managed PostgreSQL & S3-Compatible Bucket.**
2. **Deploy Backend (e.g., Render via `backend/render.yaml`):**
   - Set all required secrets (`SECRET_KEY`, `EVIDENCE_ENCRYPTION_KEY`, `DATABASE_URL`, `EVIDENCE_S3_*`).
   - Set `ENVIRONMENT=production`, `SESSION_COOKIE_SAMESITE=none`, `EVIDENCE_STORAGE_BACKEND=s3`.
   - Set `BACKEND_CORS_ORIGINS=["https://<your-vercel-domain>"]` (exact origin, never `*`).
   - Run `alembic upgrade head` once via `preDeployCommand` / release job (not inside worker startup).
   - Verify `GET https://<your-backend-domain>/api/v1/health` returns `200` with `"database": "connected"`.
3. **Deploy Frontend on Vercel:**
   - Set **Root Directory** to `frontend` (uses `frontend/vercel.json`).
   - Framework: `Next.js` | Install Command: `npm ci` | Build Command: `npm run build` | Output Directory: default Next.js output (`.next`).
   - Configure `NEXT_PUBLIC_API_URL=https://<your-backend-domain>` in Vercel Environment Variables (Production & Preview). Never place secrets in `NEXT_PUBLIC_*`.
   - Deploy and verify login, CSRF, scanner, report submission, and evidence upload across domains.

## 3. Environment Variable Reference
### Frontend (Vercel)
- `NEXT_PUBLIC_API_URL`: Public HTTPS URL of FastAPI backend (e.g. `https://api.vyuh.example`).

### Backend (Persistent Python Host)
- `ENVIRONMENT=production`
- `SECRET_KEY`: 32+ char random secret (required in production)
- `DATABASE_URL`: `postgresql+asyncpg://user:pass@host:5432/dbname`
- `BACKEND_CORS_ORIGINS`: JSON array of exact trusted frontend origins, e.g. `["https://vyuh.vercel.app"]`
- `SESSION_COOKIE_SAMESITE`: `none` (required for cross-origin Vercel <-> API cookies over HTTPS)
- `SESSION_COOKIE_DOMAIN`: Optional shared parent domain if using subdomains
- `EVIDENCE_STORAGE_BACKEND`: `s3`
- `EVIDENCE_ENCRYPTION_KEY`: Base64-encoded 32-byte AES-256-GCM key (required in production)
- `EVIDENCE_S3_BUCKET`, `EVIDENCE_S3_REGION`, `EVIDENCE_S3_ENDPOINT_URL`, `EVIDENCE_S3_ACCESS_KEY_ID`, `EVIDENCE_S3_SECRET_ACCESS_KEY`, `EVIDENCE_S3_PREFIX`
- `RATE_LIMIT_REDIS_URL`: Optional Redis URL when running multiple backend workers (default `InMemoryRateLimiter` is single-process only)
- `EXTERNAL_INTEL_ENABLED=false` (keep `false` unless explicitly opting in with `URLHAUS_AUTH_KEY`, `THREATFOX_AUTH_KEY`, `ABUSEIPDB_API_KEY`)
