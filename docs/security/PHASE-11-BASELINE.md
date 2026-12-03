# VYUH Phase 11 — Security Baseline

**Starting Checkpoint:** `3abb3f7` (`main`, clean working tree)  
**Baseline Test State:** Backend `87 passed` (`ruff` clean); Frontend `10 files / 39 passed`.

## Trust Boundaries & Architecture Inventory
1. **Browser Clients (`Citizen`, `Analyst`, `Administrator`)** $\leftrightarrow$ **Next.js 15 Frontend (`localhost:3000`)**: Untrusted client boundary; frontend route guards (`ProtectedRoute`) are UX-only, never authoritative security.
2. **Next.js Frontend** $\leftrightarrow$ **FastAPI Backend (`127.0.0.1:8000`)**: Authenticated via HttpOnly `vyuh_session` cookie + `X-CSRF-Token` double-submit header (or `Authorization: Bearer`).
3. **FastAPI Backend** $\leftrightarrow$ **SQLite / PostgreSQL (SQLAlchemy 2.0)**: Parameterized ORM queries; no raw string-interpolated SQL.
4. **FastAPI Backend** $\leftrightarrow$ **Local Evidence Vault (`data/evidence`)**: AES-256-GCM encrypted files with `0o600` permissions and SHA-256 hash-linked custody events.
5. **FastAPI Backend** $\leftrightarrow$ **External Providers (Opt-in Only)**: Disabled by default (`EXTERNAL_INTEL_ENABLED=false`); HTTPS-only allowlisted hosts (`urlhaus-api.abuse.ch`, `threatfox-api.abuse.ch`, `api.abuseipdb.com`).
