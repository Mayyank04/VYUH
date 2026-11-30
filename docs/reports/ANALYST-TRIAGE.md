# Analyst Triage Queue & Investigation Workstation

## 1. Overview
The Analyst Triage subsystem provides security operations personnel with a high-density, real-time command console to assess incoming cybercrime reports, triage observable indicators, track cross-incident correlations, and manage incident lifecycles.

Access is strictly restricted to authenticated users holding `analyst` or `administrator` roles via backend RBAC dependencies and frontend protected route guards.

---

## 2. Operational Queue (`/analyst/reports`)

The triage queue is designed for operational velocity:
- **Real-Time Indicators**:
  - Reference ID (`VYUH-YYYY-XXXXXX`).
  - Status badge (e.g., `SUBMITTED`, `TRIAGE`, `UNDER_REVIEW`, `ESCALATED`, `RESOLVED`, `CLOSED`).
  - Priority tier (`URGENT`, `HIGH`, `NORMAL`, `LOW`).
  - Active Threat badge (`ACTIVE` vs `past`).
  - Extracted IOC count badge.
  - Assigned analyst indicator.
  - Ingress timestamp.
- **Multidimensional Filtering**:
  - Filter by lifecycle status.
  - Filter by priority tier.
  - Filter by fraud category (20 categories).
  - Search by reference ID, title, affected service, or target URL.

---

## 3. Investigation Workstation (`/analyst/reports/[id]`)

The dossier workstation divides into two focused panels:

### Left Panel: Incident Dossier & Evidence
1. **Dossier Overview**: Full title, sanitized narrative, reporter UUID (if authenticated), and executive threat synopsis.
2. **Ingress Profile**: Communication vector, suspect caller/sender, target URL/handle, affected brand/entity, and financial loss details.
3. **Extracted Observables Table**: Table of all defanged indicators with provenance source fields, confidence scores, and safe one-click copy buttons.
4. **Candidate Duplicate Reports**: Cross-incident correlation showing existing reports that share matching observables or attack signals.
5. **Incident Lifecycle Audit Trail**: Full chronological ledger of all status transitions, priority updates, and assignments with recorded timestamps and actor names.

### Right Panel: Triage & Action Station
1. **Analyst Assignment**: One-click "Claim This Incident" or self-unassignment with justification.
2. **Lifecycle Governance**: Status dropdown enforced against permitted state machine transitions; mandatory audit rationale input.
3. **Priority Override**: Priority dropdown allowing analysts to adjust automated scores with mandatory operational justification.
4. **Confidential Internal Notes**: Chronological feed of private investigation notes (`internal_triage`, `investigation`, `collaboration`, `resolution_summary`) with author names and timestamps, plus an interactive note authoring form.
