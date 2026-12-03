# VYUH Phase 10 — Response Desk Architecture & Boundaries

**Status:** Authoritative Design (Phase 10A)  
**Core Principle:** Human-in-the-loop response coordination. Zero automated containment or external execution.

---

## 1. Existing Module Reuse & Non-Duplication
- **Phase 4 Incident Triage (`IncidentReport.status`, `priority`):** Preserved intact. Response Cases link to 1+ `IncidentReport` records via `response_case_incidents` without replacing triage states.
- **Phase 5 Evidence Vault & Phase 8 Risk Engine & Phase 9 External Intel:** Referenced by ID/reference only (`evidence_items`, `risk_assessments`, `intelligence_lookups`) without copying narratives or files.
- **AuditLog (`audit_service.py`):** Every consequential case transition, assignment, task completion, approval decision, manual action verification, and victim guidance handoff emits an immutable `AuditLog` record alongside `ResponseTimelineEvent`.

---

## 2. Strict Prohibitions (Zero Automated Remediation)
VYUH **never** executes:
- Automatic IP/domain blocking, firewall/DNS edits, account suspension, password resets, endpoint isolation, file deletion, or automated law-enforcement/victim messaging.
- Playbooks track human step completion only; manual external actions are recorded separately and require explicit verification (`not_verified`, `pending_verification`, `verified`, `failed`, `inconclusive`).

---

## 3. Case Lifecycle State Machine
Valid governed transitions:
- `open` $\to$ `assessing`
- `assessing` $\to$ `planning`
- `planning` $\to$ `awaiting_approval` | `in_progress`
- `awaiting_approval` $\to$ `in_progress` | `planning`
- `in_progress` $\to$ `monitoring` | `contained`
- `monitoring` $\to$ `contained`
- `contained` $\to$ `resolved`
- `resolved` $\to$ `closed`
- `closed` $\to$ `reopened`
- `reopened` $\to$ `assessing` | `planning` | `in_progress`

**Guards:**
- `contained` requires at least one `verified` manual action or completed containment task.
- `resolved` requires a non-empty `outcome_summary` and zero incomplete mandatory tasks.
- `closed` requires a `closure_rationale` and preserves complete history on `reopened`.
