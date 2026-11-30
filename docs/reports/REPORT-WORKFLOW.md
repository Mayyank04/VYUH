# Incident Report Lifecycle & Governance Workflow

## 1. Lifecycle State Machine

VYUH enforces a deterministic, auditable state machine for all incident reports. Transitions are strictly governed by `VALID_STATUS_TRANSITIONS` in `backend/app/services/incident_service.py`.

Arbitrary status jumps (such as leaping from `submitted` directly to `resolved`) are rejected by the backend with HTTP 400 and a descriptive error detailing valid next states.

```mermaid
stateDiagram-v2
    [*] --> submitted: Citizen Submission
    
    submitted --> triage: Intake Triage Review
    submitted --> closed: Out of Scope / Spam
    
    triage --> under_review: Active Investigation
    triage --> needs_information: Additional Citizen Data Required
    triage --> closed: Invalid / Rejected
    
    under_review --> escalated: Major Threat / Law Enforcement Referral
    under_review --> needs_information: Further Evidence Needed
    under_review --> resolved: Threat Neutralized / Mitigated
    under_review --> closed: Investigation Concluded
    
    needs_information --> under_review: Citizen Provides Updates
    needs_information --> closed: Expired / No Response
    
    escalated --> resolved: Action Complete
    escalated --> closed: Case Closed Post-Escalation
    
    resolved --> closed: Archival
    closed --> [*]
```

---

## 2. Status Definitions & Operational Roles

| Status | Code | Description | Next Permitted States |
| :--- | :--- | :--- | :--- |
| **Submitted** | `submitted` | Fresh report filed by citizen or operator. Pending initial triage review. | `triage`, `closed` |
| **Triage** | `triage` | Incident is being vetted by a triage analyst. Indicators are extracted and validated. | `under_review`, `needs_information`, `closed` |
| **Under Review** | `under_review` | In-depth analysis. Observables correlated across campaigns and existing cases. | `escalated`, `needs_information`, `resolved`, `closed` |
| **Needs Information** | `needs_information` | Blocked on citizen response for missing transaction receipts, URLs, or sender details. | `under_review`, `closed` |
| **Escalated** | `escalated` | High-impact fraud campaign referred to senior analysts, legal, or law enforcement. | `resolved`, `closed` |
| **Resolved** | `resolved` | Investigation completed, indicators shared to blocklists, and threat neutralized. | `closed` |
| **Closed** | `closed` | Final archival state. Record preserved for threat correlation and audit queries. | None (Terminal) |

---

## 3. Mandatory Audit Logging

Every lifecycle transition requires an analyst-authored rationale. The system automatically records:
1. `event_type`: Milestone identifier (e.g., `status_changed`, `priority_changed`, `analyst_assigned`).
2. `description`: Verbatim operational rationale entered by the acting analyst.
3. `event_time`: Precise UTC timestamp.
4. `actor_id` & `actor_name`: User identity of the operator responsible.

This timeline is permanently attached to the incident dossier and rendered chronologically in both the analyst investigation console and citizen status views.
