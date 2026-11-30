# ThreatGraph Link Analysis & Graph Queries
**Bounded Traversal, Shortest Path Discovery, and Shared Observables**
*Phase 6 Specification*

---

## 1. Overview

Link Analysis in VYUH enables cybersecurity analysts to move beyond isolated fraud reports and discover the connective tissue linking disparate incidents.

The engine provides three core link analysis queries:
1. **Bounded Neighborhood Traversal (Canvas Query):** Explores the local threat environment surrounding an entity or incident up to 3 hops.
2. **Shortest Path Search:** Computes the direct or multi-hop path connecting two arbitrary entities with natural-language reasoning.
3. **Common Neighbor / Shared Observables:** Identifies shared infrastructure (e.g., shared phone number, UPI ID, or IP) connecting two distinct entities or incidents.

---

## 2. Bounded Neighborhood Traversal

### Query Parameters
- `center_id` (optional): Entity UUID or Reference (`ENT-YYYY-XXXXXX`). When omitted, returns the highest-degree active nodes across the graph.
- `depth`: Traversal depth from center node (`1`, `2`, or `3`). Default is `1`.
- `max_nodes`: Safety boundary cap on node frontier (default: `50`, maximum: `150`).
- `include_dismissed`: Boolean flag to include analyst-dismissed false positive edges.
- `entity_types`: List of entity types to include in results.

### Frontend Coordinate Projection
The canvas API returns clean graph structures (`nodes` and `edges`) containing degrees, risk scores, labels, and defanged values. The frontend SVG engine performs in-memory force-directed simulation to project spatial layout with zero server-side rendering lag.

---

## 3. Shortest Path Search (`/paths`)

When an analyst suspects two entities are linked (e.g., a newly reported phone number and an active phishing domain), the pathfinder computes the shortest path using Breadth-First Search (BFS):

```
API Request:
GET /api/v1/analyst/threatgraph/paths?source=ENT-2026-000001&target=ENT-2026-000002&max_depth=4

API Response:
{
  "found": true,
  "length": 2,
  "path_nodes": [...],
  "path_edges": [...],
  "narrative": "Path found with 2 hop(s): 'malicious-phish[.]com' (domain) -> 'VYUH-2026-000101' (incident) via observed_in_report -> '198.51.100.42' (ipv4) via observed_in_report."
}
```

### Explainable Narrative Generation
Rather than returning raw adjacency matrices, the API constructs a human-readable narrative explaining each hop in plain English. This narrative can be pasted directly into triage reports and law enforcement evidence packets.

---

## 4. Shared Observables Discovery (`/common-neighbors`)

To determine if two incident reports or two entities share common malicious infrastructure:

```
API Request:
GET /api/v1/analyst/threatgraph/common-neighbors?entity1=ENT-2026-000001&entity2=ENT-2026-000002

API Response:
{
  "entity1": {...},
  "entity2": {...},
  "common_neighbors": [
    {
      "id": "...",
      "entity_reference": "ENT-2026-000045",
      "entity_type": "upi_id",
      "safe_display_value": "fraudster[@]okaxis",
      "report_count": 4
    }
  ],
  "count": 1
}
```

This immediately reveals shared financial accounts, hosting IPs, or contact channels linking seemingly unrelated reports.
