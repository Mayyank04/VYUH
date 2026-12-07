# VYUH Security Audit Inventory

**Audit Date:** 2026-12-07  
**Scope:** Full-stack source-level security assessment across Phases 1–12 (`backend/`, `frontend/`, `alembic/`, `demo/`, `docs/`).

## 1. Inspected Backend Components
- **Application Entry & Config:** `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/exceptions.py`, `backend/app/core/middleware.py`, `backend/app/api/router.py`, `backend/app/api/deps.py`
- **Authentication & Sessions:** `backend/app/api/v1/auth.py`, `backend/app/services/security.py`, `backend/app/services/session_service.py`, `backend/app/services/rate_limiter.py`
- **Domain Routers & Services:** `scanner.py`, `incidents.py`, `evidence.py`, `users.py`, `analyst_incidents.py`, `analyst_evidence.py`, `analyst_threatgraph.py`, `analyst_campaigns.py`, `analyst_risk.py`, `analyst_intelligence.py`, `analyst_response.py`
- **Storage, Validation & SSRF:** `backend/app/services/evidence_storage.py`, `backend/app/services/evidence_validation.py`, `backend/app/services/incident_intake.py`, `backend/app/intelligence/http_client.py`
- **Migrations & Tests:** `backend/alembic/versions/*`, `backend/tests/security/test_phase11_security.py`, `backend/tests/security/test_security_audit_regressions.py`

## 2. Inspected Frontend Components
- **Transport & Auth Context:** `frontend/src/lib/api.ts`, `frontend/src/lib/errors/apiError.ts`, `frontend/src/context/AuthContext.tsx`, `frontend/src/components/ProtectedRoute.tsx`
- **Routes & Views:** All 20 Next.js App Router pages (`frontend/src/app/**`), `frontend/next.config.ts`, `frontend/vercel.json`, `frontend/package-lock.json`
