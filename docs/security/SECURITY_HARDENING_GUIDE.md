# VYUH Security Hardening Guide

1. **Secrets & Environment:** Set `ENVIRONMENT=production`, a 32–64+ char random `SECRET_KEY`, and a 32-byte base64 `EVIDENCE_ENCRYPTION_KEY`. Never place secrets in `NEXT_PUBLIC_*`.
2. **Database:** Use Managed PostgreSQL (`postgresql+asyncpg://...`) with TLS; SQLite is rejected in production.
3. **Proxy & Rate Limiting:** Set `TRUST_PROXY_HEADERS=true` **only** when running behind a trusted reverse proxy that overwrites/strips client-supplied `X-Forwarded-For`. Wire `RATE_LIMIT_REDIS_URL` before scaling beyond 1 worker.
4. **Evidence Storage:** Use `EVIDENCE_STORAGE_BACKEND=s3` with a private S3/R2 bucket (public access blocked, server-side bucket policy enforcing TLS).
5. **CORS & Cookies:** Set `BACKEND_CORS_ORIGINS` to exact Vercel origin(s), `SESSION_COOKIE_SAMESITE=none` for cross-origin HTTPS (or shared root domain via `SESSION_COOKIE_DOMAIN`), and keep `EXTERNAL_INTEL_ENABLED=false` unless explicitly opted in.
