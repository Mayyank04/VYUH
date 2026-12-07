# Persistent FastAPI Backend Deployment

Deploy `backend/` on Render (`backend/render.yaml`), Railway, Fly.io, or a VM (`backend/Procfile`):
- **Pre-deploy Migration:** `alembic upgrade head` (run once per release, not inside worker startup).
- **ASGI Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`
- **Health Check:** `GET /api/v1/health` (verifies DB connectivity).
- **Database:** Managed PostgreSQL (`postgresql+asyncpg://...`).
- **Evidence Storage:** Private S3-compatible bucket (`EVIDENCE_STORAGE_BACKEND=s3`) with `AES-256-GCM` encryption.
