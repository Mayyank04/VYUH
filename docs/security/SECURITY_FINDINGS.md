# VYUH Security Findings & 20-Area Scorecard

## 1. 20-Category Security Scorecard

| No. | Security Category | Status | Severity | Evidence | Remediation |
|---|---|---|---|---|---|
| 1 | SQL Injection | PASS | Info | Parameterized SQLAlchemy 2.0 ORM queries; `sa.text("SELECT 1")` only in `/health`. | No change needed. |
| 2 | XSS | PASS | Info | 0 `dangerouslySetInnerHTML` / `innerHTML` sinks in `frontend/src/`; indicators defanged. | No change needed. |
| 3 | CSRF | PASS | Info | `verify_csrf_protection` enforced on all state-changing `POST`/`PUT`/`PATCH`/`DELETE` routes across all 12 v1 routers. | Verified across all routers. |
| 4 | Insecure Uploads | PASS | Info | Extension + magic-byte validation, SVG/PE/ELF/Mach-O rejection, AES-256-GCM at rest, `nosniff` + `attachment`. | Added upload rate limiting (`30/min`). |
| 5 | IDOR / BOLA | PASS | Info | Server-side ownership & org isolation enforced (`test_phase11_security.py`); citizen/analyst separation. | Verified. |
| 6 | Rate Limiting | PARTIAL -> PASS (Single-Worker) | Medium | Public `/scanner/analyze/*`, `POST /reports`, `POST /evidence` lacked limits; `get_client_ip` trusted `X-Forwarded-For` unconditionally. | Fixed in `scanner.py`, `incidents.py`, `evidence.py`, `rate_limiter.py` (`TRUST_PROXY_HEADERS=False`). Process-local only until Redis wired. |
| 7 | JWT / Session Secrets | NOT APPLICABLE (JWT) / PASS (Sessions) | Info | VYUH uses server-side SHA-256 hashed 256-bit random session tokens in `HttpOnly` cookies, not JWT. Production rejects default `SECRET_KEY`. | Audited session lifecycle. |
| 8 | Exposed API Secrets | PASS | Info | Only `.env.example` templates tracked in Git; no real keys in repo or `NEXT_PUBLIC_*`. | Verified via `git ls-files`. |
| 9 | Password Hashing | PASS | Info | Argon2id (`time_cost=3, memory_cost=65536, parallelism=4`) via `argon2-cffi`. | Verified in `security.py` & `config.py`. |
| 10 | MFA | PARTIAL | Medium | No TOTP / MFA enrollment or verification implemented in current scope. | Staged TOTP implementation plan documented. |
| 11 | CORS | PASS | Info | Explicit `BACKEND_CORS_ORIGINS`; production rejects `*` wildcard; `test_cors_rejects_untrusted_origin` passes. | Verified. |
| 12 | Token Storage | PASS | Info | Zero auth tokens in `localStorage`/`sessionStorage` (only `vyuh-theme` UI preference); `HttpOnly` cookies used. | Verified. |
| 13 | Backend Authorization | PASS | Info | `get_current_user`, `require_analyst`, `require_administrator` enforced on all protected FastAPI routes. | Verified. |
| 14 | Database RLS | PARTIAL | Medium | Application-level org isolation enforced; PostgreSQL Row-Level Security policies are not implemented. | Staged PostgreSQL RLS plan documented. |
| 15 | Webhook Signatures | NOT APPLICABLE | Info | VYUH exposes zero webhook endpoints. | Verified via repo search. |
| 16 | SSRF | PASS | Info | Strict HTTPS + `ALLOWED_PROVIDER_HOSTS` allowlist + `follow_redirects=False` + `validate_resolved_ip` blocking private/loopback/link-local IPs. | Added DNS-rebinding IP check in `http_client.py`. |
| 17 | Source Maps | PASS | Info | `frontend/.next/static/chunks/*.map` absent (`NO_CLIENT_SOURCEMAPS`) in production build. | Verified on `.next` build output. |
| 18 | Default Credentials | PASS | Info | Synthetic `DemoUser123!` confined to `demo/seed_demo.py` (`.example` emails); production rejects default `SECRET_KEY`. | Verified. |
| 19 | Sensitive Logging | PASS | Info | `DataMinimizer` scrubs cards/Aadhaar; `http_client.py` avoids header logging; `exceptions.py` omits stack traces from 500 JSON. | Verified. |
| 20 | Vulnerable Dependencies | PARTIAL | High | `npm audit --omit=dev` reports `postcss <=8.5.22` (1 High, 1 Moderate) inside `next@15.5.29` (fix requires breaking `next@16.5.0`); `pip-audit` not installed locally. | Documented; avoid blind breaking major upgrade. |

## 2. Detailed Confirmed Findings Remediated in This Audit
- **SEC-01 (Medium): Unconditional `X-Forwarded-For` Trust in Rate Limiter** — `backend/app/services/rate_limiter.py:get_client_ip` allowed attackers to spoof `X-Forwarded-For` and bypass login/register rate limits. Fixed via `TRUST_PROXY_HEADERS` (default `False`).
- **SEC-02 (Medium): Missing Rate Limiting on Public Scanner, Report Submission & Evidence Upload** — `backend/app/api/v1/scanner.py`, `incidents.py`, `evidence.py` lacked per-IP/per-user rate limits. Fixed using `SCANNER_RATE_LIMIT_PER_MINUTE=60` and `UPLOAD_RATE_LIMIT_PER_MINUTE=30`.
- **SEC-03 (Low/Defense-in-Depth): SSRF DNS-Resolution Private-IP Validation** — `backend/app/intelligence/http_client.py` now validates resolved IPs via `socket.getaddrinfo` + `ipaddress` before connecting.
