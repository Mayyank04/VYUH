# VYUH — Live Competition Demo Guide

## 1. Pre-Demo Preparation (2 Minutes)
1. Ensure migrations are current (`cd backend && ./.venv/bin/alembic upgrade head`).
2. Seed clean synthetic data:
   ```bash
   backend/.venv/bin/python demo/seed_demo.py --reset-demo
   backend/.venv/bin/python demo/seed_demo.py
   ```
3. Start Backend (`uvicorn app.main:app --port 8000`) and Frontend (`npm run dev` or `npm run start`).

## 2. Demo Accounts (Password: `DemoUser123!`)
- **Citizen:** `citizen.demo@vyuh.example`
- **Analyst:** `analyst.demo@vyuh.example`
- **Lead Analyst:** `lead.demo@vyuh.example`
- **Administrator:** `admin.demo@vyuh.example`

## 3. 5-Minute Live Walkthrough
1. **Threat Scanner (`/scanner`):** Paste `http://verify-kyc-portal.example/kyc-update` and show instant deterministic rule findings.
2. **Citizen Report (`/report`):** Sign in as `citizen.demo@vyuh.example` and show PII scrubbing + explicit consent.
3. **Evidence Vault (`/evidence`):** Show `VYUH-EVD-2026-DEMO01` (`AES-256-GCM` encrypted, SHA-256 verified, hash-linked custody chain).
4. **ThreatGraph (`/analyst/threatgraph`):** Sign in as `analyst.demo@vyuh.example`. Show `verify-kyc-portal[.]example` linking `VYUH-2026-DEMO01`, `DEMO02`, and `DEMO03`, while `gmail[.]com` is dampened as generic infrastructure.
5. **Campaigns & Risk (`/analyst/campaigns`, `/analyst/risk`):** Inspect `VYUH-CMP-2026-DEMO01` (`Confirmed`) and the deterministic factor-level risk breakdown.
6. **Response Desk (`/analyst/response`):** Sign in as `lead.demo@vyuh.example`. Show `VYUH-RSP-2026-DEMO01`, Lead Analyst approval, manual registrar action log, and `VictimGuidanceRecord` (Helpline 1930) handed off to the citizen.
