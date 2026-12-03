# VYUH Phase 12 — Release Baseline

**Starting Checkpoint:** `577ae6f` (`main`, Phase 11 Security Hardening & Research Evaluation)  
**Uncommitted Pre-Existing Work Preserved:** `vercel.json`, `frontend/src/lib/api.ts`, `evidenceApi.ts`, `threatgraphApi.ts` (multi-service Vercel deployment support).

## Verified Application Routes (17 Active App Pages)
- **Public / Auth:** `/`, `/login`, `/register`, `/privacy`
- **Citizen Workspace:** `/dashboard`, `/scanner`, `/reports`, `/reports/[id]`, `/settings`
- **Analyst & Admin Workstations:** `/analyst/reports`, `/analyst/reports/[id]`, `/analyst/evidence`, `/analyst/threatgraph`, `/analyst/campaigns`, `/analyst/risk`, `/analyst/intelligence`, `/settings/intelligence`, `/analyst/response`

## Baseline Health
- Backend Pytest: `93 passed`, `ruff` clean.
- Frontend Vitest: `10 test files, 39 passed`, `tsc` clean, Next.js build `19/19` routes.
- Known Demo Limitations: External intelligence lookups remain disabled by default (`EXTERNAL_INTEL_ENABLED=false`) so the core competition demo operates 100% offline at ₹0 without API keys.
