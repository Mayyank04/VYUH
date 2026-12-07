# Environment Variables

See the complete reference in [ENVIRONMENT-VARIABLES.md](../release/ENVIRONMENT-VARIABLES.md).
- **Frontend (`frontend/.env.local`):** `NEXT_PUBLIC_API_URL` (never store secrets in `NEXT_PUBLIC_*`).
- **Backend (`backend/.env`):** `ENVIRONMENT`, `SECRET_KEY`, `DATABASE_URL`, `BACKEND_CORS_ORIGINS`, `SESSION_COOKIE_SAMESITE`, `EVIDENCE_STORAGE_BACKEND`, `EVIDENCE_ENCRYPTION_KEY`, `EVIDENCE_S3_*`, `EXTERNAL_INTEL_ENABLED=false`.
