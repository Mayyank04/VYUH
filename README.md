# VYUH — Unified Digital Threat Intelligence & Protection Platform

> **"See the threat. Connect the evidence. Protect the next victim."**

[![Status: Phase 12 Final Release](https://img.shields.io/badge/Status-Phase%2012%20Final%20Release-0ea5e9?style=flat-square)](./docs/release/FINAL-RELEASE-REPORT.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981?style=flat-square)](./LICENSE)
[![Security: OWASP ASVS Aligned](https://img.shields.io/badge/Security-ASVS%20Aligned-f97316?style=flat-square)](./docs/security/PHASE-5-SECURITY-REVIEW.md)
[![Design Standard: Global Human-Quality](https://img.shields.io/badge/Design%20Standard-Antigravity%20Global-8b5cf6?style=flat-square)](./DESIGN.md)

---

## 1. Executive Overview

VYUH is an open-source, local-first cybersecurity command-center and threat intelligence platform designed for citizens, security analysts, and enterprise investigators. It replaces generic AI-generated templates with an authentic, high-density, evidence-first investigation environment.

### Core Architectural Pillars:
- **Incident Reporting & Structured Fraud Intake:** Supportive, 4-step progressive disclosure citizen intake desk with automated data minimization and payment card/Aadhaar scrubbing.
- **Analyst Triage & Lifecycle Workstation:** Real-time triage queue, candidate duplicate correlation, status state machine governance, priority overrides, and private internal notes.
- **Zero-Network Static Threat Scanner:** Advanced URL static heuristics, message intelligence, and observable indicator extraction operating strictly in memory without outbound network calls, target crawls, or DNS lookups.
- **Hardened Authentication & Sessions:** Argon2id password hashing, 256-bit server-side session tokens, HttpOnly/SameSite cookies, CSRF protection, and in-memory rate limiting.
- **Centralized RBAC Governance:** Explicit authorization policies (`Citizen`, `Analyst`, `Administrator`). Citizens cannot self-elevate to privileged roles.
- **Deep Maritime Command-Center Aesthetic:** Grounded on a `#080c14` maritime navy foundation with strict WCAG 2.1 AA text contrast (> 7:1) and crisp hairline borders (`#1f2d42`). Zero purple orbs, zero glassmorphism, zero fake metrics.
- **Local-First & Zero-Telemetry:** Runs completely on your local workstation without unprompted outbound data leakage or tracking pixels.

---

## 2. Platform Architecture & Documentation

```
/Users/mayankgautam/Desktop/cyber/
├── DESIGN.md                                 # Authoritative Design System Specification
├── docs/
│   ├── architecture/
│   │   ├── ARCHITECTURE.md                   # System topology & service boundaries
│   │   ├── DATABASE.md                       # PostgreSQL/SQLite schema & Alembic models
│   │   ├── AUTHENTICATION.md                 # Argon2id, session tokens, and cookie lifecycle
│   │   └── AUTHORIZATION.md                  # Centralized RBAC policies & dependencies
│   ├── scanner/
│   │   ├── SCANNER-ARCHITECTURE.md           # Threat scanner system architecture
│   │   ├── URL-ANALYSIS.md                   # Static URL heuristic rules & evaluation
│   │   ├── MESSAGE-ANALYSIS.md               # Social engineering & message intelligence
│   │   ├── INDICATOR-EXTRACTION.md           # IOC extraction & defanging specifications
│   │   ├── RISK-SCORING.md                   # Deterministic 0-100 explainable scoring model
│   │   └── SCANNER-EVALUATION.md             # Empirical test evaluation & benchmarks
│   ├── reports/
│   │   ├── INCIDENT-REPORTING-ARCHITECTURE.md# Intake engine & data minimization architecture
│   │   ├── REPORT-WORKFLOW.md                # Lifecycle state machine & governance
│   │   ├── INDICATOR-PROVENANCE.md           # Static extraction provenance & defanging
│   │   ├── REPORT-PRIVACY.md                 # Secret scrubbing & private analyst notes
│   │   └── ANALYST-TRIAGE.md                 # Triage queue operations & workstation
│   ├── evidence/
│   │   ├── EVIDENCE-VAULT-ARCHITECTURE.md    # Evidence vault system & ingestion gates
│   │   ├── EVIDENCE-STORAGE.md               # Local AES-256-GCM storage abstraction
│   │   ├── EVIDENCE-SECURITY.md              # Active malware & stored XSS prevention
│   │   ├── EVIDENCE-CHAIN-OF-CUSTODY.md      # Hash-linked append-only forensic ledger
│   │   ├── EVIDENCE-PRIVACY-RETENTION.md     # Citizen deletion requests & governance
│   │   └── EVIDENCE-API.md                   # Citizen & analyst evidence API reference
│   ├── design/
│   │   ├── VYUH-DESIGN-AUDIT.md              # Route inventory & design audit
│   │   ├── DESIGN-DECISIONS.md               # Architectural design rationale
│   │   └── UI-ROADMAP.md                     # Authoritative 12-phase development roadmap
│   ├── security/
│   │   ├── PHASE-2-SECURITY-REVIEW.md        # Authentication & RBAC security review
│   │   ├── PHASE-3-SECURITY-REVIEW.md        # Scanner threat model & ReDoS/SSRF review
│   │   ├── PHASE-4-SECURITY-REVIEW.md        # Incident intake & triage security review
│   │   └── PHASE-5-SECURITY-REVIEW.md        # Evidence vault & custody security review
│   └── development/
│       ├── LOCAL-SETUP.md                    # Local development runbook
│       ├── PHASE-2-REPORT.md                 # Phase 2 delivery report
│       ├── PHASE-3-REPORT.md                 # Phase 3 master delivery report
│       ├── PHASE-4-REPORT.md                 # Phase 4 master delivery report
│       └── PHASE-5-REPORT.md                 # Phase 5 master delivery report
├── frontend/                                 # Next.js 15, React 19, TypeScript, Tailwind, Vitest
└── backend/                                  # Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, Pytest
```

---

## 3. Authoritative 12-Phase Roadmap

1. **Phase 1 — Repository, Architecture, Design System & Setup** *(Complete)*
2. **Phase 2 — Database, Authentication, RBAC, Dashboard Shell & Navigation** *(Complete)*
3. **Phase 3 — Threat Scanner** *(Operational & Verified)*
4. **Phase 4 — Incident Reporting, Structured Fraud Intake & Analyst Triage** *(Operational & Verified)*
5. **Phase 5 — Evidence Vault & Forensic Chain of Custody** *(Operational & Verified)*
6. **Phase 6 — ThreatGraph Intelligence Canvas & Entity Resolution** *(Operational & Verified)*
7. **Phase 7 — Campaign Detection & Clustered Threat Analysis** *(Operational & Verified)*
8. **Phase 8 — Risk Engine & Composite Scoring** *(Operational & Verified)*
9. **Phase 9 — External Intelligence Integrations** *(Operational & Verified)*
10. **Phase 10 — Response Desk & Remediation Coordination** *(Operational & Verified)*
11. **Phase 11 — Security Hardening & Research Evaluation** *(Operational & Verified)*
12. **Phase 12 — Competition Demonstration, Documentation & Release** *(Complete & Released)*

### Competition & Release Docs
- [Final Release Report](./docs/release/FINAL-RELEASE-REPORT.md) · [Demo Guide](./docs/release/DEMO-GUIDE.md) · [Known Limitations](./docs/release/KNOWN-LIMITATIONS.md)
- [Presentation Deck](./presentation/VYUH-Final-Presentation.pptx) · [One-Page Summary](./presentation/ONE-PAGE-SUMMARY.md) · [Judging Q&A](./presentation/JUDGING-QA.md)

---

## 4. Local Development Quickstart

Detailed step-by-step instructions are available in [docs/development/LOCAL-SETUP.md](./docs/development/LOCAL-SETUP.md).

### Quick Commands:
```bash
# 1. Backend setup & migrations
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
DATABASE_URL="sqlite+aiosqlite:///vyuh_dev.db" alembic upgrade head
pytest

# 2. Start backend server (Port 8000)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 3. Frontend setup & tests
cd ../frontend
npm install
npm run typecheck
npm run test
npm run build

# 4. Start frontend server (Port 3000)
npm run dev
```

---

## 5. License & Attribution

VYUH is distributed under the MIT License. Design patterns are informed by analytical research of production systems cataloged in `awesome-design-md`.
