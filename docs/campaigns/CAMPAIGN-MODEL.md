# VYUH Campaign Data Model & Schema Specification
**Relational Architecture, Memberships, Explanations, and Audit Logs**
*Phase 7 Specification*

---

## 1. Overview

The Campaign Data Model is designed to integrate seamlessly with existing Phase 4 `incident_reports`, Phase 5 `evidence_items`, and Phase 6 `graph_entities` without redundant data duplication.

```
+-----------------------------------------------------------------------------------------+
|                                        campaigns                                        |
+-----------------------------------------------------------------------------------------+
| id: UUID (PK)                                                                           |
| campaign_reference: VARCHAR(64) UNIQUE (VYUH-CMP-YYYY-XXXXXX)                           |
| name: VARCHAR(255) (neutral title, e.g. "Payment Identifier Cluster: fraudster@okaxis") |
| description: TEXT                                                                       |
| status: VARCHAR(32) (candidate, under_review, confirmed, rejected, monitoring, etc.)    |
| detection_source: VARCHAR(64) (automated_detection, analyst_created)                    |
| detection_algorithm_version: VARCHAR(32) (default 'v1.0.0')                             |
| detection_run_id: UUID (FK -> campaign_detection_runs.id, nullable)                     |
| primary_signal_type: VARCHAR(64) (e.g. shared_upi_id, shared_domain)                     |
| confidence_level: VARCHAR(32) (low, medium, high)                                       |
| incident_count, entity_count, relationship_count: INTEGER                               |
| first_observed_at, last_observed_at: TIMESTAMPTZ (UTC)                                  |
| reviewed_by_id: UUID (FK -> users.id, nullable)                                         |
| reviewed_at: TIMESTAMPTZ (nullable)                                                     |
| analyst_rationale, rejection_reason: TEXT (nullable)                                    |
| dedup_signature: VARCHAR(128) (indexed for stable deduplication)                        |
| is_monitored, is_archived: BOOLEAN                                                      |
| created_at, updated_at: TIMESTAMPTZ                                                     |
+-----------------------------------------------------------------------------------------+
            ^                                                       ^
            | 1:N                                                   | 1:N
+---------------------------------------+   +---------------------------------------+
|     campaign_incident_memberships     |   |      campaign_entity_memberships      |
+---------------------------------------+   +---------------------------------------+
| id: UUID (PK)                         |   | id: UUID (PK)                         |
| campaign_id: UUID (FK)                |   | campaign_id: UUID (FK)                |
| incident_id: UUID (FK -> reports.id)  |   | entity_id: UUID (FK -> entities.id)   |
| membership_status: VARCHAR(32)        |   | entity_role: VARCHAR(32)              |
| membership_type: VARCHAR(32)          |   | is_primary_pivot: BOOLEAN             |
| inclusion_reason: TEXT                |   | is_generic_infrastructure: BOOLEAN    |
| supporting_entity_ids: JSON           |   | membership_type: VARCHAR(32)          |
| supporting_relationship_ids: JSON     |   | inclusion_reason: TEXT                |
| added_by_id: UUID (FK -> users.id)    |   | supporting_incident_ids: JSON         |
| added_at, removed_at: TIMESTAMPTZ     |   | added_at: TIMESTAMPTZ                 |
| analyst_rationale: TEXT               |   | UQ(campaign_id, entity_id)            |
| UQ(campaign_id, incident_id)          |   +---------------------------------------+
+---------------------------------------+
            |
            | 1:N
+---------------------------------------+   +---------------------------------------+
|    campaign_candidate_explanations    |   |        campaign_detection_runs        |
+---------------------------------------+   +---------------------------------------+
| id: UUID (PK)                         |   | id: UUID (PK)                         |
| campaign_id: UUID (FK)                |   | run_reference: VARCHAR(64) UNIQUE     |
| explanation_type: VARCHAR(64)         |   | algorithm_version: VARCHAR(32)        |
| signal_strength: VARCHAR(32)          |   | run_mode: VARCHAR(32)                 |
| signal_specificity: VARCHAR(32)       |   | status: VARCHAR(32)                   |
| explanation_text: TEXT                |   | configuration: JSON                   |
| supporting_entity_ids: JSON           |   | started_at, completed_at: TIMESTAMPTZ |
| supporting_incident_ids: JSON         |   | duration_seconds: FLOAT               |
| supporting_relationship_ids: JSON     |   | incidents_evaluated: INTEGER          |
| rule_identifier, rule_version: VARCHAR|   | entities_evaluated: INTEGER           |
| limitations: TEXT                     |   | candidates_generated: INTEGER         |
| created_at: TIMESTAMPTZ               |   | candidates_updated: INTEGER           |
+---------------------------------------+   | groups_rejected_by_rules: INTEGER     |
                                            | error_summary: TEXT                   |
                                            | initiated_by_id: UUID (FK -> users.id)|
                                            | created_at: TIMESTAMPTZ               |
                                            +---------------------------------------+
```

---

## 2. Table Specifications

### 2.1 `campaigns`
Stores candidate and confirmed clusters.
- Opaque reference format: `VYUH-CMP-YYYY-XXXXXX` (e.g. `VYUH-CMP-2026-000101`).
- Indexes: `ix_campaigns_status`, `ix_campaigns_dedup`, `ix_campaigns_dates`, `ix_campaigns_primary_signal`.

### 2.2 `campaign_incident_memberships`
Maintains the set of incident reports assigned to a campaign.
- Unique constraint: `(campaign_id, incident_id)` prevents duplicate associations.
- `membership_type`: `automated_detection` (algorithm generated) vs. `manual_analyst` (manually attached by analyst).
- `membership_status`: `active` or `removed` (soft removal preserves audit history).

### 2.3 `campaign_entity_memberships`
Associates canonical `GraphEntity` records with a campaign.
- `is_primary_pivot`: Flags the core observable that triggered the cluster (e.g. shared UPI ID or shared domain).
- `is_generic_infrastructure`: Discloses attached generic entities (e.g. cloud hosting IP).

### 2.4 `campaign_candidate_explanations`
Stores reproducible, human-readable explanations and explicit limitations for every candidate.

### 2.5 `campaign_detection_runs`
Maintains chronological execution records of background detection and reconciliation runs, including performance duration and rejected group counts.
