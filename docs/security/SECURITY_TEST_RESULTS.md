# VYUH Security Test Results

**Execution Date:** 2026-12-07  
**Environment:** macOS Apple Silicon, Python 3.12.15, Node.js / Next.js 15.5.29, SQLite test DB.

## 1. Backend Security & Regression Suite
- `cd backend && ./.venv/bin/ruff check .`: **All checks passed!** (`0` errors)
- `cd backend && ./.venv/bin/pytest tests/ -v`: **`107 passed` in `4.87s`** (`0` failed, `0` skipped)
  - `tests/security/test_phase11_security.py`: `6 passed`
  - `tests/security/test_security_audit_regressions.py`: `7 passed` (XFF spoofing, scanner rate limiting, SSRF private/loopback IP blocking, untrusted CORS origin)
  - `tests/test_production_readiness.py`: `7 passed`
- `cd backend && ./.venv/bin/alembic current`: `9c1d3e5f7a9b (head)`

## 2. Frontend Security, Typecheck & Build
- `cd frontend && npm run lint` (`tsc --noEmit`): Exited `0`
- `cd frontend && npm run typecheck`: Exited `0`
- `cd frontend && npm test -- --run --reporter=dot`: **`11 passed (11)` test files, `41 passed (41)` tests**
- `cd frontend && rm -rf .next && npm run build`: **`20/20` pages generated cleanly**, `0` client `.map` source maps emitted.
- `cd frontend && npm audit --omit=dev`: Reported `2` transitive vulnerabilities (`postcss <=8.5.22`, 1 High / 1 Moderate inside `next@15.5.29`, fix requires `next@16.5.0`).
- `pip-audit`: Unavailable in `backend/.venv` (noted explicitly in `SECURITY_LIMITATIONS.md`).
