# VYUH — Complete Environment Variable Reference

## 1. Frontend (Vercel — `Root Directory: frontend`)
Configure in **Vercel Project Settings -> Environment Variables** (Preview & Production):

| Variable | Required | Exposure | Description |
|---|---|---|---|
| `NEXT_PUBLIC_API_URL` | **Yes (Production & Preview)** | Public (Browser) | Absolute HTTPS URL of your persistent FastAPI backend (e.g. `https://api.vyuh.example`). In `NODE_ENV=production`, missing or invalid URLs fail fast instead of silently hitting the Vercel domain. |
| `BACKEND_URL` | Optional (SSR) | Server-side | Optional server-side override if SSR fetches use a different internal/public backend URL. |

**Never place secrets (`SECRET_KEY`, `DATABASE_URL`, `EVIDENCE_ENCRYPTION_KEY`, S3 keys, or external intel API keys) in `NEXT_PUBLIC_*` variables.**

---

## 2. Backend (Persistent Python Host — `backend/`)
Configure in your Render / Railway / Fly.io / VM environment:

| Variable | Required in Production | Default (Dev) | Description |
|---|---|---|---|
| `ENVIRONMENT` | **Yes** (`production`) | `development` | Enables production security validators (`SECRET_KEY`, PostgreSQL, CORS, S3, `Secure` cookies). |
| `SECRET_KEY` | **Yes** | dev placeholder | 32–64+ char random hex secret for session signing. Default dev key is rejected in production. |
| `DATABASE_URL` | **Yes** | `postgresql+asyncpg://...` | Managed PostgreSQL async URL (`postgresql+asyncpg://...`). SQLite is **rejected** in production. |
| `BACKEND_CORS_ORIGINS` | **Yes** | `["http://localhost:3000",...]` | JSON array of exact trusted Vercel frontend origins (e.g. `["https://vyuh.vercel.app"]`). Wildcard `*` is rejected. |
| `SESSION_COOKIE_SAMESITE` | **Yes** (`none` cross-origin) | `lax` | Set to `none` when Vercel frontend and FastAPI backend are on different domains over HTTPS. |
| `SESSION_COOKIE_DOMAIN` | Optional | `None` | Optional shared parent domain if frontend & backend share a root domain (e.g. `.vyuh.example`). |
| `EVIDENCE_STORAGE_BACKEND` | **Yes** (`s3`) | `local` | Use `s3` for durable object storage in production; `local` is for local dev/tests only. |
| `EVIDENCE_ENCRYPTION_KEY` | **Yes** | `""` (PBKDF2 in dev) | Base64-encoded 32-byte AES-256-GCM master key. Required explicitly in production. |
| `EVIDENCE_S3_BUCKET` | **Yes** (when `s3`) | `""` | Private S3/R2/MinIO bucket name (must have public access blocked). |
| `EVIDENCE_S3_REGION` | Recommended | `ap-south-1` | Bucket region (use `auto` for Cloudflare R2). |
| `EVIDENCE_S3_ENDPOINT_URL` | Optional | `""` | Custom S3-compatible endpoint URL (required for Cloudflare R2 / MinIO). |
| `EVIDENCE_S3_ACCESS_KEY_ID` | **Yes** (when `s3`) | `""` | IAM/R2 access key with read/write/delete scoped to the evidence bucket. |
| `EVIDENCE_S3_SECRET_ACCESS_KEY` | **Yes** (when `s3`) | `""` | IAM/R2 secret access key. |
| `EVIDENCE_S3_PREFIX` | Optional | `vyuh-evidence/` | Object key prefix inside the bucket. |
| `RATE_LIMIT_REDIS_URL` | Optional | `""` | Redis URL for multi-worker rate limiting (default `InMemoryRateLimiter` is single-worker only). |
| `EXTERNAL_INTEL_ENABLED` | Keep `false` by default | `false` | Global opt-in gate for manual external intelligence lookups. |
| `URLHAUS_AUTH_KEY` / `THREATFOX_AUTH_KEY` / `ABUSEIPDB_API_KEY` | Optional | `""` | Optional third-party API keys (only used when `EXTERNAL_INTEL_ENABLED=true`). |
