# VYUH — Synthetic Demonstration Environment Guide

**Script:** `demo/seed_demo.py`  
**Budget & Network:** ₹0, 100% offline, zero real PII, reserved `.example` domains only.

## Quick Commands
```bash
# Seed complete end-to-end synthetic scenario (idempotent)
backend/.venv/bin/python demo/seed_demo.py

# Reset ONLY synthetic demo records (preserves ordinary user data)
backend/.venv/bin/python demo/seed_demo.py --reset-demo
```

## Synthetic Demo Accounts (Password: `DemoUser123!`)
- **Citizen:** `citizen.demo@vyuh.example`
- **Analyst:** `analyst.demo@vyuh.example`
- **Lead Analyst (Approver):** `lead.demo@vyuh.example`
- **Administrator:** `admin.demo@vyuh.example`

## Preloaded Scenario Flow
1. **Scanner & Incidents:** `VYUH-2026-DEMO01`, `DEMO02`, `DEMO03` targeting `verify-kyc-portal[.]example` and `demo-upi@example`.
2. **Evidence Vault:** `VYUH-EVD-2026-DEMO01` encrypted with AES-256-GCM and SHA-256 verified.
3. **ThreatGraph & Campaign:** `VYUH-CMP-2026-DEMO01` grouping the 3 reports while excluding `gmail[.]com`.
4. **Risk Engine:** Deterministic composite score, calculation trace, and missing-info gaps.
5. **Response Desk:** `VYUH-RSP-2026-DEMO01` with Phishing Playbook, secondary analyst approval, verified manual action, and `1930` / `cybercrime.gov.in` victim guidance.
