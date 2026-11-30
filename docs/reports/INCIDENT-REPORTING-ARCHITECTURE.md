# VYUH Incident Reporting & Structured Fraud Intake Architecture

## 1. Architectural Mission
In digital fraud investigations, speed and structured data collection determine whether a threat can be neutralized before claiming further victims. Most fraud reports arrive as disconnected narratives, unstructured complaint forms, or isolated screenshots without usable intelligence observables.

VYUH Phase 4 establishes the structured intake engine and operational triage workstation. It transforms raw victim reports into normalized incident records, extracts defanged technical indicators, computes explainable risk priority, generates factual summaries, and provides security analysts with a dedicated investigation console.

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    Citizen([Citizen Reporter]) -->|Progressive Intake Form| IntakeAPI[POST /api/v1/reports]
    IntakeAPI --> DataMinimizer[Data Minimizer & Sanitizer]
    DataMinimizer --> IndicatorExtractor[Static Indicator Extractor]
    DataMinimizer --> SummaryEngine[Deterministic Summary Engine]
    DataMinimizer --> PriorityClassifier[Explainable Priority Classifier]
    DataMinimizer --> RefIdGen[Collision-Checked Reference Generator]
    
    IndicatorExtractor --> DB[(PostgreSQL / SQLite Database)]
    SummaryEngine --> DB
    PriorityClassifier --> DB
    RefIdGen --> DB
    
    DB --> CitizenAPI[GET /api/v1/reports/my]
    CitizenAPI --> CitizenDesk[Citizen Reporting Desk]
    
    DB --> AnalystAPI[GET /api/v1/analyst/reports]
    AnalystAPI --> AnalystQueue[Analyst Triage Queue]
    AnalystAPI --> DuplicateDetector[Cross-Incident Duplicate Engine]
    AnalystAPI --> AnalystDesk[Analyst Investigation Workstation]
    AnalystDesk --> NotesEngine[Private Internal Notes]
    AnalystDesk --> LifecycleGov[Lifecycle State Machine]
    LifecycleGov --> TimelineAudit[(Timeline Audit Trail)]
```

---

## 3. Core Database Models & Schema

The incident reporting system is implemented in `backend/app/models/incident.py` and mapped to SQLAlchemy 2.0 with PostgreSQL/SQLite compatibility:

1. **`IncidentReport` (`incident_reports`)**:
   - `id`: UUID Primary Key.
   - `report_reference`: Collision-checked unique string format `VYUH-YYYY-XXXXXX`.
   - `reporter_user_id`: Foreign key to `users.id` (nullable for anonymous reporting).
   - `category`: Centralized `IncidentCategory` enum (20 distinct cybercrime categories).
   - `title`: Short synopsis (max 200 chars).
   - `description`: Detailed sanitized narrative.
   - `channel`: Ingress vector (`sms`, `phone_call`, `messaging_app`, `website`, etc.).
   - `suspected_sender`, `target_url`, `affected_service`: Structured observable source fields.
   - `financial_loss_occurred`, `estimated_loss_amount`, `currency`: Loss attributes.
   - `status`: Lifecycle enum (`submitted`, `triage`, `under_review`, `needs_information`, `escalated`, `resolved`, `closed`).
   - `priority`: Priority tier (`low`, `normal`, `high`, `urgent`).
   - `ongoing`: Boolean flag indicating active, real-time fraud threats.
   - `report_summary`: Deterministically generated threat summary.
   - `redaction_status`: Audit record of secret scrubbing (`clean`, `scrubbed`).

2. **`IncidentReportIndicator` (`incident_report_indicators`)**:
   - `id`: UUID Primary Key.
   - `report_id`: Foreign key to `incident_reports.id` (CASCADE delete).
   - `indicator_type`: `url`, `domain`, `ipv4`, `ipv6`, `email`, `phone`, `crypto_wallet`, etc.
   - `raw_value`: Captured raw value.
   - `normalized_value`: Standardized value (lowercase domain, stripped scheme, etc.).
   - `defanged_value`: Safe display format (`hxxps://`, `[.]`, etc.).
   - `source_field`: Data provenance marker (`target_url`, `suspected_sender`, `description`).
   - `context_snippet`: Surrounding sentence or field context.
   - `confidence`: Heuristic extraction confidence score (`high`, `medium`, `low`).

3. **`IncidentReportTimelineEvent` (`incident_report_timeline`)**:
   - Immutable audit trail of every status transition, priority override, and assignment event.
   - Stores `event_type`, `description`, `event_time`, `actor_id`, and `actor_name`.

4. **`IncidentReportNote` (`incident_report_notes`)**:
   - Internal analyst-only communications (`internal_triage`, `investigation`, `collaboration`, `resolution_summary`).
   - Foreign keys to report and author.
   - Completely inaccessible to citizen roles.

5. **`IncidentReportAssignment` (`incident_report_assignments`)**:
   - Historical analyst assignment records with timestamps and claim justifications.

---

## 4. Subsystem Pipelines

### A. Data Minimization & Secret Scrubbing
Before writing records to persistent storage, `DataMinimizer.sanitize_text` intercepts all narrative text and metadata fields:
- Scans for 13-19 digit payment card numbers (PANs) satisfying Luhn or test ranges, immediately redacting them to `[REDACTED-CARD-*XXXX]`.
- Scans for 12-digit Indian Aadhaar identifiers (`\b\d{4}\s?\d{4}\s?\d{4}\b`), redacting to `[REDACTED-AADHAAR-*XXXX]`.
- Enforces a zero-retention guarantee for CVV, PIN, and netbanking credentials.

### B. Observable Extraction & Provenance
Reuses the verified Phase 3 `IndicatorExtractor` from `backend/app/scanner/indicator_extractor.py`:
- Extracts URLs, hostnames, IPv4, IPv6, email addresses, and international phone numbers.
- Records exact provenance metadata (`source_field`, `context_snippet`, `confidence`).
- Guarantees zero outbound network queries (no DNS, WHOIS, or HTTP probing).

### C. Deterministic Threat Synopsis
`DeterministicSummaryGenerator` constructs clear, factual summaries without reliance on black-box external LLMs:
- Formats structured statements based on category, affected service, communication channel, active threat status, and loss amount.

### D. Explainable Priority Classifier
`PriorityClassifier` computes baseline urgency according to deterministic rules:
- **`URGENT`**: Category is `digital_arrest`, active threat with loss $\ge$ 100,000 INR, or multiple high-severity factors.
- **`HIGH`**: Active ongoing threat, loss $\ge$ 50,000 INR, or high-risk categories (`banking_fraud`, `account_takeover`).
- **`NORMAL`**: Standard incident reports with past threat status.
- **`LOW`**: Informational reports with no loss and inactive threats.
- Security analysts maintain override authority with mandatory auditable rationales.

---

## 5. Privacy Boundary & RBAC

| Operation | Citizen Role | Analyst Role | Administrator Role |
| :--- | :--- | :--- | :--- |
| **Submit Report** | Allowed (Self/Anon) | Allowed | Allowed |
| **View Own Reports** | Allowed (`/api/v1/reports/my`) | Allowed | Allowed |
| **View Internal Analyst Notes** | **Forbidden (Hidden)** | Allowed | Allowed |
| **View Other Citizens' Reports** | **Forbidden (404/403)** | Allowed | Allowed |
| **View Duplicate Candidates** | **Forbidden (Hidden)** | Allowed | Allowed |
| **Transition Incident Status** | **Forbidden (403)** | Allowed | Allowed |
| **Override Incident Priority** | **Forbidden (403)** | Allowed | Allowed |
| **Claim / Assign Reports** | **Forbidden (403)** | Allowed | Allowed |
