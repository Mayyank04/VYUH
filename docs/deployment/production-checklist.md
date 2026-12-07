# Production Readiness Checklist

- [ ] `ENVIRONMENT=production` set on backend.
- [ ] Strong random `SECRET_KEY` and 32-byte base64 `EVIDENCE_ENCRYPTION_KEY` configured.
- [ ] Managed PostgreSQL `DATABASE_URL` configured (SQLite is blocked in production).
- [ ] Private S3/R2 bucket configured (`EVIDENCE_STORAGE_BACKEND=s3`, public access blocked).
- [ ] `BACKEND_CORS_ORIGINS` set to exact Vercel origin(s) (no `*` wildcard).
- [ ] `SESSION_COOKIE_SAMESITE=none` configured for cross-origin HTTPS cookies (or shared root domain via `SESSION_COOKIE_DOMAIN`).
- [ ] `NEXT_PUBLIC_API_URL` configured in Vercel Preview & Production environments.
- [ ] `EXTERNAL_INTEL_ENABLED=false` unless explicitly opted in.
- [ ] `alembic upgrade head` executed and `/api/v1/health` verified `200`.
