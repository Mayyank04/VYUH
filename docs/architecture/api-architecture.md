# API Architecture (`/api/v1`)

All endpoints are registered centrally in `backend/app/api/router.py` under `/api/v1/`:
- `/api/v1/auth/*` — Registration, login, logout, session management, CSRF.
- `/api/v1/users/*` — Authenticated user profile updates.
- `/api/v1/scanner/*` — Public/authenticated static URL, message, and combined scans + user history.
- `/api/v1/reports/*` & `/api/v1/analyst/reports/*` — Citizen intake and analyst triage.
- `/api/v1/evidence/*` & `/api/v1/analyst/evidence/*` — Encrypted evidence upload, download, verification, custody.
- `/api/v1/analyst/threatgraph/*` — Entity resolution, canvas, path finding, merges.
- `/api/v1/analyst/campaigns/*` — Campaign clustering, review, split, merge.
- `/api/v1/analyst/risk/*` — Deterministic scoring, methodology, overrides.
- `/api/v1/analyst/intelligence/*` — Opt-in external intel lookups and provider settings.
- `/api/v1/analyst/response/*` — Response cases, playbooks, approvals, manual logs, victim guidance.

Every response includes `X-Request-ID`, and errors return structured JSON (`detail` + `error: { code, message, request_id }`).
