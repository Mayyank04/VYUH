# VYUH — UI Roadmap & Evolution Plan

**Date:** 2026-11-30  
**Status:** Phase 1 In Progress | Phases 2–12 Pending  
**Platform:** VYUH (Unified Digital Threat Intelligence & Protection Platform)  

---

## Roadmap Overview

This roadmap defines the visual, experiential, and architectural evolution of the VYUH interface across its planned 12 engineering phases. Per execution directives, **only Phase 1 is executed in this run**. Subsequent phases are scheduled sequentially.

```mermaid
flowchart LR
    P1["Phase 1: Architecture & Design System (CURRENT)"] --> P2["Phase 2: Auth, RBAC & Core Shell"]
    P2 --> P3["Phase 3: Threat Scanner & Detection"]
    P3 --> P4["Phase 4: Evidence Vault & Cryptographic Chain"]
    P4 --> P5["Phase 5: Threat Graph & Cytoscape Canvas"]
    P5 --> P6["Phase 6: Incident Reporting & Triage Queue"]
    P6 --> P7["Phase 7: Campaign Correlation & Timelines"]
    P7 --> P8["Phase 8: Response Desk & Playbooks"]
    P8 --> P9["Phase 9: Real-time Telemetry & WebSockets"]
    P9 --> P10["Phase 10: Advanced Forensics & ML Explainability"]
    P10 --> P11["Phase 11: Security Hardening & Audit Logging"]
    P11 --> P12["Phase 12: Production Readiness & Release"]
```

---

## Detailed Phase Breakdown

### Phase 1: Repository Inspection, Architecture & Project Setup (ACTIVE)
- **Scope:**
  - Complete workspace inspection and baseline audit (`docs/design/VYUH-DESIGN-AUDIT.md`).
  - Author project-specific `DESIGN.md` defining semantic tokens, typography, layout rules, and anti-slop guidelines.
  - Document design decisions and rejected patterns (`docs/design/DESIGN-DECISIONS.md`).
  - Initialize isolated local Git repository for `/Users/mayankgautam/Desktop/cyber`.
  - Establish modular multi-service directory structure (`frontend/`, `backend/`, `docs/`).
  - Configure frontend environment: Next.js 15, React 19, TypeScript 5, Tailwind CSS, Lucide icons, Vitest test harness.
  - Configure backend environment: Python 3.12, FastAPI, Pydantic v2, Pytest, Ruff linter.
  - Establish command-center layout shell and verifiable health/telemetry endpoint (`/api/v1/health`).
  - Execute end-to-end verification (build, lint, typecheck, tests).

---

### Phase 2: Authentication, RBAC & Core Navigation Shell (PENDING)
- **Scope:**
  - Implement Argon2id password hashing and JWT/session management.
  - Build accessible, high-contrast `/login` and `/register` interfaces.
  - Build universal persistent command-center navigation shell with keyboard shortcuts (`Cmd+K`).
  - Implement RBAC role switcher (Viewer, Analyst, Lead Investigator, Admin).

---

### Phase 3: Threat Scanner & Analysis Workspace (PENDING)
- **Scope:**
  - Build `/scanner` workspace for IOC submission (SHA-256, URL, IP, Domain).
  - Implement input sanitization and cryptographic validation.
  - Display explainable detection rationale with confidence breakdowns.

---

### Phase 4: Evidence Vault & Cryptographic Ledger (PENDING)
- **Scope:**
  - Build `/vault` interface with chain-of-custody tracking.
  - Display SHA-256 and SHA-3 verification states with accessible status indicators.
  - Implement evidence download and integrity re-verification tooling.

---

### Phase 5: Threat Graph Canvas (PENDING)
- **Scope:**
  - Build `/graph` workspace with Cytoscape.js.
  - High-performance WebGL/canvas rendering for threat actor networks and infrastructure nodes.
  - Drawer inspection pane for focused node telemetry.

---

### Phase 6: Incident Reporting & Analyst Triage Queue (PENDING)
- **Scope:**
  - Build accessible `/incidents/report` multi-step submission flow.
  - Build `/queue` keyboard-navigable incident prioritization view with SLA tracking.

---

### Phase 7: Campaign Correlation & Timeline Engine (PENDING)
- **Scope:**
  - Build `/campaigns` timeline visualization.
  - Multi-incident clustering and actor infrastructure mapping.

---

### Phase 8: Response Desk & Containment Playbooks (PENDING)
- **Scope:**
  - Build `/response` containment execution workspace.
  - Playbook trigger confirmation modals and blast radius estimates.

---

### Phase 9: Real-time Telemetry & Streaming Updates (PENDING)
- **Scope:**
  - WebSocket pipeline for live incident alerts.
  - Operator presence awareness and optimistic UI updates.

---

### Phase 10: Advanced Forensics & ML Explainability (PENDING)
- **Scope:**
  - Feature-attribution visualizations (SHAP/LIME-inspired factor charts).
  - PCAP inspection and hex-viewer integration.

---

### Phase 11: Security Hardening, Accessibility & Compliance Audit (PENDING)
- **Scope:**
  - Full WCAG 2.1 AA screen-reader audit.
  - CSP (Content Security Policy) hardening, CORS restriction, rate-limit stress tests.

---

### Phase 12: Production Readiness & Container Deployment (PENDING)
- **Scope:**
  - Production multi-stage Dockerfiles.
  - Complete end-to-end regression testing and user documentation.
