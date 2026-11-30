# VYUH — UI Roadmap & Evolution Plan

**Date:** 2026-11-30  
**Status:** Phase 2 Active | Phase 1 Complete | Phases 3–12 Pending  
**Platform:** VYUH (Unified Digital Threat Intelligence & Protection Platform)  

---

## 1. Authoritative 12-Phase Roadmap Overview

This roadmap defines the visual, experiential, and architectural evolution of the VYUH platform across its 12 engineering phases. **Phase 2 is currently active.** Phases 3 through 12 are scheduled sequentially.

```mermaid
flowchart LR
    P1["Phase 1: Architecture & Setup (DONE)"] --> P2["Phase 2: Database, Auth, RBAC & Shell (ACTIVE)"]
    P2 --> P3["Phase 3: Threat Scanner"]
    P3 --> P4["Phase 4: Incident Reporting & Extraction"]
    P4 --> P5["Phase 5: Evidence Vault"]
    P5 --> P6["Phase 6: ThreatGraph"]
    P6 --> P7["Phase 7: Campaign Detection"]
    P7 --> P8["Phase 8: Risk Engine"]
    P8 --> P9["Phase 9: External Intel Integrations"]
    P9 --> P10["Phase 10: Response Desk"]
    P10 --> P11["Phase 11: Security Hardening & Research"]
    P11 --> P12["Phase 12: Competition & Release Prep"]
```

---

## 2. Phase Breakdown

### Phase 1: Repository, Architecture, Design System & Setup (COMPLETE)
- Workspace baseline inspection and design audit.
- Authoritative `DESIGN.md` in root (deep maritime navy palette, typography, anti-slop rules).
- Scaffolding of decoupled frontend (Next.js 15) and backend (FastAPI, Python 3.12).
- Git repository initialization and baseline verification.

---

### Phase 2: Database, Authentication, RBAC, Dashboard Shell & Navigation (ACTIVE)
- **Database:** PostgreSQL connectivity via async SQLAlchemy 2.0, Alembic migrations, typed models.
- **Models:** Users, Organizations, Memberships, Sessions, and Audit Logs.
- **Authentication:** Argon2id password hashing, cryptographically random session tokens (stored hashed, transferred via HttpOnly SameSite=Lax cookie), session rotation, rate limiting, and CSRF protection.
- **RBAC:** Centralized role enforcement (`Citizen`, `Analyst`, `Administrator`). Citizen is the immutable default on registration; administrative promotion is controlled.
- **Frontend Application Shell:** Tactile maritime navy layout, responsive sidebar/header navigation with authenticated user state.
- **Views:** Login, Register, Protected Dashboard Shell, Profile & Settings foundations, Privacy policy disclosure.

---

### Phase 3: Threat Scanner (PENDING)
- Multi-IOC scanner workspace (SHA-256/SHA-3 hashes, domains, URLs, IPv4/IPv6).
- Explainable classification scores and heuristic attribution breakdown.

---

### Phase 4: Incident Reporting & Indicator Extraction (PENDING)
- Accessible incident reporting workflow for citizens and organizations.
- Automated forensic indicator extraction from text, email headers, and file uploads.

---

### Phase 5: Evidence Vault (PENDING)
- Cryptographic evidence integrity ledger (immutable SHA-256 chain of custody).
- Artifact download, integrity re-verification, and tamper detection markers.

---

### Phase 6: ThreatGraph (PENDING)
- Interactive Cytoscape.js canvas for threat actor infrastructure correlation.
- Multi-hop graph traversal and cluster inspection drawers.

---

### Phase 7: Campaign Detection (PENDING)
- Cross-incident correlation and temporal attack timeline visualization.
- Clustering algorithms identifying coordinated threat actor campaigns.

---

### Phase 8: Risk Engine (PENDING)
- Scoring algorithms combining indicator confidence, asset criticality, and victim impact.
- Prioritized triage queues for incident responders.

---

### Phase 9: External Intelligence Integrations (PENDING)
- Ingestion pipelines for OSINT feeds, NVD/CVE tracking, MISP, and threat exchange formats.

---

### Phase 10: Response Desk (PENDING)
- Incident containment playbooks, remediation tracking, and cross-team notification dispatches.

---

### Phase 11: Security Hardening & Research Evaluation (PENDING)
- Comprehensive penetration testing, strict CSP enforcement, OWASP ASVS compliance review.
- Research paper benchmarking and detection accuracy evaluation.

---

### Phase 12: Competition Demonstration, Documentation & Release (PENDING)
- End-to-end hackathon demo workflows, interactive seeded investigation scenarios, and final release packaging.
