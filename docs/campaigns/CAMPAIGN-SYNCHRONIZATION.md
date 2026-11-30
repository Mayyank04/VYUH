# VYUH Campaign Synchronization & Reconciliation Engine
**Ingestion Architecture, Idempotency Guarantees, and Background Run Monitoring**
*Phase 7 Specification*

---

## 1. Overview

Campaign Analysis is synchronized with VYUH's core telemetry through:
1. **Continuous Graph Synchronization:** Incident reports, threat scans, and evidence files update canonical `GraphEntity` and `GraphRelationship` records via `GraphSyncService`.
2. **Deterministic Detection Runs:** The Campaign Detection Engine evaluates the active graph and updates candidate clusters.
3. **Idempotent Reconciliation:** Full historical backfills can be executed safely at any time without duplicating candidates.

---

## 2. Detection Run Modes

- `FULL_RECONCILE`: Evaluates all active incident reports and graph entities across the configured time window (default 90 days).
- `INCREMENTAL`: Scans only recently updated entities and incident submissions.
- `MANUAL_TRIGGER`: Analyst-initiated execution from the Campaign Workstation UI.

---

## 3. Idempotency Invariants

Repeated executions of `CampaignService.run_detection`:
1. Use `dedup_signature = f"{pivot_entity.entity_type}:{pivot_entity.normalized_key}"` to identify existing candidate clusters.
2. Update incident counts and timestamps on existing records.
3. **Preserve Human Decisions:** Clusters marked `CONFIRMED`, `MONITORING`, or `REJECTED` by analysts maintain their review status.
4. Record performance telemetry (`duration_seconds`, `incidents_evaluated`, `candidates_generated`, `groups_rejected_by_rules`) in `campaign_detection_runs`.
