# VYUH ThreatGraph Architecture & System Design
**Phase 6 Flagship Technical Specification**
*Status: Verified & Production-Ready*

---

## 1. Executive Overview

VYUH ThreatGraph transforms fragmented digital fraud reports, static threat scans, and forensic evidence artifacts into a **connected, explainable, cross-incident intelligence graph**.

Rather than treating digital fraud incidents as isolated tickets, ThreatGraph enables cybersecurity analysts to:
1. Automatically resolve disparate observable indicators (domains, IPs, URLs, phone numbers, UPI IDs, crypto addresses, and brands) into **canonical entities**.
2. Uncover shared infrastructure across incidents via **bounded relational graph analysis**.
3. Trace multi-hop connection paths with **human-readable, explainable reasoning**.
4. Conduct collaborative link analysis, entity merges, and verification workflows with **immutable audit logging**.

---

## 2. Architectural Principles & Constraints

### 2.1 ₹0 Infrastructure & Local-First Execution
VYUH operates under a ₹0 infrastructure budget, optimized for developer workstations (macOS Apple Silicon M4, 16 GB RAM). Rather than requiring heavy external graph database clusters (e.g., Neo4j or Amazon Neptune) which incur license fees, dedicated JVM memory overhead, and separate backup pipelines, ThreatGraph is engineered using an **Adjacency-List Relational Graph Architecture** backed by standard PostgreSQL and SQLite.

### 2.2 Bounded Exploration & DoS Resilience
Graph traversals without boundaries risk exponential memory exhaustion ($O(b^d)$ blowup). ThreatGraph enforces strict query boundaries:
- **Maximum Traversal Depth:** 3 hops (default: 1–2).
- **Maximum Node Frontier:** 150 nodes.
- **Maximum Edge Frontier:** 300 edges.
- **Cycle Prevention:** Visited-set tracking across BFS frontiers.
- **Timeout & Paging:** Bounded response payloads prevent client or server thread starvation.

### 2.3 Explainability Over Black-Box Scoring
Every relationship in ThreatGraph carries:
- `confidence`: `high`, `medium`, or `low`.
- `confidence_explanation`: Plain-language attribution detailing exactly *why* the link exists (e.g., `"Domain malicious-phish.com resolves to IP 198.51.100.42 via DNS A record"`).
- `relationship_origin`: `deterministic_extraction`, `infrastructure_co_occurrence`, or `analyst_asserted`.

---

## 3. Database Schema Architecture

ThreatGraph persists graph state across four normalized relational tables with dedicated foreign keys, cascading rules, and multi-column indexes:

```
+-----------------------------------------------------------------------------------------+
|                                      graph_entities                                     |
+-----------------------------------------------------------------------------------------+
| id: UUID (PK)                                                                           |
| entity_reference: VARCHAR(64) UNIQUE (ENT-YYYY-XXXXXX)                                  |
| entity_type: VARCHAR(32)                                                                |
| canonical_value: TEXT                                                                   |
| safe_display_value: TEXT (defanged)                                                     |
| normalized_key: VARCHAR(512) (indexed)                                                   |
| status: VARCHAR(32) (active, merged, dismissed)                                         |
| verification_status: VARCHAR(32) (unverified, analyst_verified, false_positive)         |
| risk_score: INTEGER (0-100)                                                             |
| report_count: INTEGER                                                                   |
| observation_count: INTEGER                                                              |
| scanner_count: INTEGER                                                                  |
| evidence_count: INTEGER                                                                 |
| first_seen: TIMESTAMPTZ                                                                 |
| last_seen: TIMESTAMPTZ                                                                  |
| merged_into_id: UUID (FK -> graph_entities.id, nullable)                                |
+-----------------------------------------------------------------------------------------+
            ^                                                       ^
            | 1:N                                                   | 1:N (Source & Target)
+---------------------------+                           +---------------------------------+
|    entity_observations    |                           |       graph_relationships       |
+---------------------------+                           +---------------------------------+
| id: UUID (PK)             |                           | id: UUID (PK)                   |
| entity_id: UUID (FK)      |                           | relationship_reference: VARCHAR |
| source_type: VARCHAR(32)  |                           | source_id: UUID (FK)            |
| source_record_id: VARCHAR |                           | target_id: UUID (FK)            |
| report_id: UUID (FK, opt) |                           | relationship_type: VARCHAR(64)  |
| scan_id: UUID (FK, opt)   |                           | confidence: VARCHAR(16)         |
| evidence_id: UUID(FK, opt)|                           | confidence_explanation: TEXT    |
| source_field: VARCHAR(64) |                           | origin: VARCHAR(32)             |
| extraction_method: VARCHAR|                           | is_bidirectional: BOOLEAN       |
| extraction_confidence: VR |                           | is_dismissed: BOOLEAN           |
| observation_time: TSTZ    |                           | analyst_reviewed_state: VARCHAR |
+---------------------------+                           | report_count: INTEGER           |
                                                        | first_seen: TIMESTAMPTZ         |
                                                        | last_seen: TIMESTAMPTZ          |
                                                        +---------------------------------+
```

### 3.1 `graph_entities`
Represents unique canonical threat entities. Each entity is keyed by `(entity_type, normalized_key)` ensuring strict idempotency and de-duplication.

### 3.2 `entity_observations`
Represents an empirical occurrence of an entity in a specific artifact (Incident Report, Threat Scan, or Evidence Vault artifact). Preserves forensic provenance and context.

### 3.3 `graph_relationships`
Represents edges connecting two entities. Includes confidence ratings, explainable descriptions, directionality flags, and review status.

### 3.4 `entity_merge_history`
Preserves an audit trail when duplicate or alias entities are merged, storing the surviving entity, subsumed entity, analyst rationale, and a full snapshot of the subsumed entity's state prior to merge.

---

## 4. Bounded Traversal Engine

The graph query engine implements an in-memory Breadth-First Search (BFS) directly over indexed relational lookups:

```
Alg: BoundedNeighborhoodTraversal(center_id, depth, max_nodes, max_edges)
1. visited_nodes = {center_id}
2. frontier = {center_id}
3. collected_edges = []
4. for d = 1 to depth:
5.     next_frontier = []
6.     edges = query_relationships(source_in(frontier) OR target_in(frontier))
7.     for edge in edges:
8.         if edge in collected_edges: continue
9.         collected_edges.add(edge)
10.        neighbor = edge.other_endpoint(frontier)
11.        if neighbor not in visited_nodes:
12.            visited_nodes.add(neighbor)
13.            next_frontier.add(neighbor)
14.            if len(visited_nodes) >= max_nodes: break
15.        if len(collected_edges) >= max_edges: break
16.    frontier = next_frontier
17. return (visited_nodes, collected_edges)
```

This guarantees:
- Fast query execution (typically `< 15ms` in local SQLite and PostgreSQL).
- Deterministic response sizes formatted specifically for frontend rendering.
- No possibility of circular infinite loops.

---

## 5. Security & RBAC Enforcement

Access to ThreatGraph is strictly restricted:
- **Analyst & Administrator:** Full access to canvas queries, entity dossiers, 1-hop expansions, pathfinding, manual assertions, verification updates, and merges.
- **Citizen:** Blocked with `403 Forbidden` across all ThreatGraph endpoints. Citizens can only view their own reported incident status and evidence integrity records.
- **Sensitive Data Filtering:** OTPs, PINs, passwords, CVVs, full card numbers, and Aadhaar numbers are blocked from canonical entity ingestion.
