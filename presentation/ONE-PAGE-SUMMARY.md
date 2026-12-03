# VYUH — One-Page Executive Summary

**Product:** VYUH — Unified Digital Threat Intelligence & Protection Platform  
**Tagline:** See the threat. Connect the evidence. Protect the next victim.  
**Architecture:** Local-first · Privacy-conscious · Explainable · Human-in-the-loop · ₹0 Infrastructure Budget  

---

## 1. The Problem
Citizens and organizations face fast-moving digital fraud (phishing URLs, fake KYC portals, spoofed UPI handles, scam messages). Yet:
- **Reports are siloed:** Victims submit isolated complaints; analysts cannot easily see that three separate reports share the same phishing domain or UPI handle.
- **Evidence degrades:** Screenshots and message captures lack cryptographic integrity verification and tamper-evident custody trails.
- **Automation is risky:** Black-box ML scores confuse analysts, and automated takedowns or blocking without human verification risk collateral damage.

## 2. The VYUH Solution
VYUH unifies citizen protection and analyst threat intelligence into one deterministic, transparent workflow:
1. **Immediate Triage (`/scanner`):** Deterministic URL & message scanner inspects suspicious links and texts locally without external network leakage.
2. **Privacy-First Reporting (`/report`):** Guided intake validates and redacts sensitive PII (Aadhaar, PAN, card numbers, phone, email) before persistence.
3. **Encrypted Evidence Vault (`/evidence`):** Stores files with AES-256-GCM encryption at rest and verifies integrity via an append-only SHA-256 hash-linked custody ledger.
4. **ThreatGraph (`/threatgraph`):** Extracts canonical indicators, resolves entities, builds typed cross-incident relationships, and dampens generic providers (e.g., `gmail.com`).
5. **Campaign Detection (`/campaigns`):** Clusters recurring incidents around high-specificity shared pivots with explicit analyst confirmation/rejection.
6. **Composite Risk Engine (`/risk`):** Computes deterministic, explainable `0–100` risk scores with factor-level weights and versioned rules.
7. **Opt-In External Intel (`/intelligence`):** Manually triggered, SSRF-guarded lookups with local response caching and explicit privacy disclosures.
8. **Response Desk (`/response`):** Coordinates human-approved remediation tasks, manual registrar/bank reporting logs, and victim protection guidance (e.g., India Cybercrime Helpline 1930).

## 3. Verified Engineering & Security Metrics (Phase 11 Benchmark)
- **Test Suite:** `93` backend tests (`pytest`) + `39` frontend unit tests (`vitest`) + `19/19` Next.js production pages built cleanly.
- **Security Hardening:** Role-based access control (RBAC) across citizen/analyst/lead/admin roles, JWT + CSRF protection, SSRF private-IP/DNS-rebinding guards, and encrypted evidence isolation.
- **Deterministic Risk Engine:** `50/50` identical runs (`1` unique score, `1` unique fingerprint).
- **Threat Scanner (Synthetic N=30 Benchmark):** Precision `1.000`, Recall `0.600`, F1 `0.750`, FPR `0.000` (rule-based baseline).
- **Local M4 Performance (Median):** URL scan `0.0117 ms`, Message scan `0.0072 ms`, Risk computation `0.0238 ms`, AES-256-GCM 64 KB `0.0200 ms`.
