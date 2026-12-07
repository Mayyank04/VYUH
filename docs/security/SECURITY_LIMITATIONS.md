# VYUH Security Limitations

1. **Process-Local Rate Limiter:** `InMemoryRateLimiter` protects single-worker deployments; multi-worker production scaling requires wiring a shared Redis backend to `RATE_LIMIT_REDIS_URL`.
2. **Missing MFA (TOTP):** Multi-factor authentication is not implemented. Staged plan: add `pyotp` TOTP enrollment, encrypted secret storage, and hashed recovery codes for analyst/admin accounts first.
3. **Missing PostgreSQL Row-Level Security (RLS):** Tenant/organization isolation is enforced at the FastAPI service layer, not via database-level PostgreSQL RLS policies.
4. **Transitive `postcss` Vulnerability in `next@15.5.29`:** `npm audit --omit=dev` flags `postcss <=8.5.22` (1 High, 1 Moderate); remediation requires a breaking major upgrade to `next@16.5.0`.
5. **Unavailable Tooling:** `pip-audit` is not installed in `backend/.venv`, so Python transitive CVE scanning was not executed automatically.
6. **Hardware/Storage Erasure:** Standard filesystem/S3 deletion removes active access to encrypted blobs, but cannot guarantee physical media erasure on SSDs or cloud object storage.
