# ThreatGraph Continuous Synchronization & Backfill Engine
**Ingestion Hooks, Provenance Tracing & Idempotent Backfill Architecture**
*Phase 6 Specification*

---

## 1. Overview

ThreatGraph is maintained in real-time through event-driven ingestion hooks embedded within VYUH's core services. As citizens submit incident reports, analysts execute threat scans, or evidence files are preserved, ThreatGraph automatically ingests the observable indicators and establishes topological relationships.

In addition, an **idempotent reconciliation backfill engine** allows complete synchronization of historical records at any time.

---

## 2. Real-Time Ingestion Hooks

ThreatGraph integrates directly into three existing VYUH service modules:

### 2.1 Incident Report Hook (`sync_incident_to_graph`)
Located in `app.services.graph_sync`:
- Triggered by `incident_service.create_incident_report`.
- Creates/resolves an `INCIDENT` entity node for the report (`VYUH-YYYY-XXXXXX`).
- Ingests structured indicators from the report:
  - Phone numbers -> `contacts_phone` edge to incident.
  - Phishing URLs -> `observed_in_report` edge to incident.
  - Extracted domains -> `uses_domain` edge to URL.
  - Financial identifiers (UPI, Crypto, Bank) -> `shares_identifier` edge to incident.
  - Targeted brand/organization -> `impersonates_brand` edge to incident.
- Creates pairwise `co_occurs_in_report` edges between all indicators observed within the same incident.

### 2.2 Threat Scanner Hook (`sync_scan_to_graph`)
Located in `app.services.graph_sync`:
- Triggered by `scan_service.scan_url_or_message`.
- Extracts normalized URL, domain, sender phone, and extracted indicators.
- Creates `observed_in_scan` relationships with extraction confidence and details.

### 2.3 Evidence Vault Hook (`sync_evidence_to_graph`)
Located in `app.services.graph_sync`:
- Triggered by `evidence_service.upload_evidence_file`.
- Associates cryptographic SHA-256 evidence metadata to the parent incident and any observed indicators.
- Creates `supported_by_evidence` edges.

---

## 3. Idempotent Backfill & Reconciliation Engine

For disaster recovery, system initialization, or schema migrations, ThreatGraph provides an idempotent backfill service (`reconcile_all`):

```python
results = graph_sync.reconcile_all(db)
# Returns:
# {
#   "status": "success",
#   "reports_synced": 42,
#   "scans_synced": 18,
#   "evidence_synced": 12,
#   "duration_seconds": 0.45
# }
```

### Idempotency Invariants
1. `(entity_type, normalized_key)` unique constraints prevent duplicate entity generation.
2. `(source_type, source_record_id, entity_id, source_field)` observation matching prevents duplicate observations.
3. Directed and bidirectional edge matching prevents duplicate relationships between identical endpoints.
4. Safe to run concurrently or repeatedly without inflating entity or relationship counts.

---

## 4. Operational Monitoring & Sync Status

Analysts can inspect synchronization health via:
- **API:** `GET /api/v1/analyst/threatgraph/sync-status`
- **Response:**
  - `status`: `"healthy"`
  - `total_entities`: Count of canonical entities.
  - `total_relationships`: Count of relationships.
  - `total_observations`: Total forensic observations recorded.
  - `last_sync`: Timestamp of most recent observation.
- **Manual Trigger:** `POST /api/v1/analyst/threatgraph/reconcile` from the analyst workstation UI.
