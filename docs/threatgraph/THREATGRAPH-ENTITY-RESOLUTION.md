# ThreatGraph Entity Resolution & Merge Mechanics
**Resolution Pipeline, Deduplication, and Transactional Merges**
*Phase 6 Specification*

---

## 1. Resolution Pipeline Overview

Entity Resolution is the process of identifying whether an incoming observable matches an existing entity in the intelligence store or represents a novel threat observable.

In VYUH, entity resolution follows a strict **two-tier model**:
1. **Automated Deterministic Resolution:** Exact matching against canonical normalized keys.
2. **Analyst-Supervised Entity Merging:** Manual reconciliation of distinct entities that represent identical real-world infrastructure or threat actors.

```
Incoming Observable (e.g. "hxxps://Fraud-Bank[.]com:443/login?utm=1&id=2")
             |
             v
   [ Canonical Normalization ] -> key: "https://fraud-bank.com/login?id=2"
             |
             v
   [ Database Lookup: (entity_type, normalized_key) ]
            /         \
     (Match Found)     (No Match)
          /               \
         v                 v
[ Update Counters & ]   [ Create New GraphEntity ]
[ Add Observation   ]   [ Record Observation    ]
```

---

## 2. Automated Deterministic Resolution

When an observable indicator is processed by `graph_service.get_or_create_entity`:
1. The indicator is normalized according to its `EntityType`.
2. A database query checks for an active entity with identical `(entity_type, normalized_key)`.
3. **If Found:**
   - The entity's `report_count`, `observation_count`, or `scanner_count` is incremented.
   - `last_seen` timestamp is updated if the observation is newer.
   - A new `EntityObservation` record is attached linking the empirical artifact.
4. **If Merged Entity:**
   - If the matched entity was previously merged (`status == "merged"`), resolution automatically follows the `merged_into_id` pointer to the canonical surviving entity.
5. **If Not Found:**
   - A new `GraphEntity` record is inserted with reference `ENT-YYYY-XXXXXX`.
   - Initial timestamps and observations are recorded.

---

## 3. Analyst-Supervised Entity Merging

In threat intelligence operations, two observables may possess different normalized keys but represent identical threat infrastructure (e.g., an IP address and a domain resolved to it, or two alias handles used by the same threat actor).

Analysts can execute an entity merge through the UI or `POST /api/v1/analyst/threatgraph/entities/merge`.

### 3.1 Merge Invariants & Safeguards
- **Survivor Identity:** The `target_entity_id` is designated the survivor and retains its reference ID.
- **Subsumed Status:** The `source_entity_id` status is updated to `merged`, with `merged_into_id` set to `target_entity_id`.
- **Counter Consolidation:** The survivor's observation and incident counts are updated by adding the subsumed entity's tallies.
- **Relationship Repointing:**
  - All edges pointing to or originating from `source_entity_id` are repointed to `target_entity_id`.
  - Self-loops (edges where source equals target) are pruned.
  - Duplicate edges (where an edge of the same type already connects the survivor) have their counters combined.
- **Observation Repointing:** All `EntityObservation` records attached to the subsumed entity are repointed to the survivor.
- **Audit Snapshot:** A complete JSON snapshot of the subsumed entity's attributes is preserved in `entity_merge_history`.
- **Audit Event:** An immutable audit record is logged with actor ID, rationale, and target references.

---

## 4. Rollback and Recovery

Because `entity_merge_history` stores the subsumed entity's pre-merge state snapshot, any erroneous merge can be programmatically audited or reversed:
1. Re-activate the subsumed entity (`status = "active"`).
2. Restore original `merged_into_id = NULL`.
3. Repoint observations and relationships using the historical snapshot IDs.
