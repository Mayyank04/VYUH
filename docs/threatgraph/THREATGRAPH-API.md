# ThreatGraph REST API Reference
**Analyst Intelligence Workstation Endpoints**
*Base Path: `/api/v1/analyst/threatgraph`*

---

## 1. Authentication & Authorization

All ThreatGraph endpoints require a valid JWT Bearer token representing an authenticated user with `analyst` or `admin` role. Requests from users with the `citizen` role are rejected with `403 Forbidden`.

---

## 2. Endpoints Summary

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Fetch bounded canvas subgraph (nodes, edges, metadata) |
| `GET` | `/stats` | Operational telemetry and top shared indicators |
| `GET` | `/entities` | Paginated search and inventory directory of entities |
| `GET` | `/entities/{id_or_ref}` | Detailed entity dossier, observations, and connections |
| `GET` | `/entities/{id_or_ref}/neighbors` | 1-hop neighborhood expansion for a specific node |
| `POST` | `/entities/{id}/verify` | Update entity verification status (verified, false positive) |
| `POST` | `/entities/merge` | Transactionally merge duplicate entities into a survivor |
| `POST` | `/relationships` | Create an analyst-asserted link between two entities |
| `POST` | `/relationships/{id}/review` | Confirm or dismiss a relationship with audit rationale |
| `GET` | `/paths` | Compute shortest path between two entities with narrative |
| `GET` | `/common-neighbors` | Find shared observables connecting two entities |
| `POST` | `/reconcile` | Trigger full idempotent graph backfill from reports & scans |
| `GET` | `/sync-status` | Operational health check of graph synchronization |
| `GET` | `/export` | Export sanitized graph data (JSON or CSV format) |

---

## 3. Detailed Endpoint Specifications

### 3.1 `GET /` — ThreatGraph Canvas Subgraph
Returns nodes and edges formatted for interactive visualization.
- **Query Parameters:**
  - `center_id` (string, optional): Entity UUID or `ENT-YYYY-XXXXXX` reference.
  - `depth` (int, default `1`, max `3`): Traversal hops from center.
  - `max_nodes` (int, default `50`, max `150`): Cap on frontier nodes.
  - `entity_types` (string list, optional): Filter by entity types.
  - `include_dismissed` (bool, default `false`): Include dismissed edges.
  - `q` (string, optional): Text search filter on label/canonical value.
- **Response (200 OK):**
  ```json
  {
    "nodes": [
      {
        "id": "uuid",
        "entity_reference": "ENT-2026-000001",
        "entity_type": "domain",
        "label": "malicious-phish.com",
        "safe_label": "malicious-phish[.]com",
        "degree": 3,
        "report_count": 2,
        "risk_score": 85,
        "status": "active",
        "verification_status": "analyst_verified",
        "first_seen": "2026-11-30T20:00:00Z",
        "last_seen": "2026-11-30T21:00:00Z"
      }
    ],
    "edges": [
      {
        "id": "uuid",
        "relationship_reference": "REL-2026-000001",
        "source": "uuid-1",
        "target": "uuid-2",
        "relationship_type": "uses_ip",
        "label": "Uses Ip",
        "confidence": "high",
        "confidence_explanation": "Domain resolves to IP via DNS A record.",
        "is_dismissed": false,
        "analyst_reviewed_state": "confirmed",
        "report_count": 1
      }
    ],
    "metadata": {
      "total_nodes": 1,
      "total_edges": 1,
      "center_id": null,
      "depth": 1,
      "truncated": false
    }
  }
  ```

---

### 3.2 `GET /stats` — Telemetry & Top Connected Observables
- **Response (200 OK):**
  ```json
  {
    "total_entities": 142,
    "total_relationships": 289,
    "total_observations": 512,
    "active_incidents_graphed": 48,
    "entity_type_breakdown": { "domain": 40, "ipv4": 50, "phone": 25, "url": 27 },
    "relationship_type_breakdown": { "uses_ip": 80, "observed_in_report": 120 },
    "top_shared_entities": [
      {
        "reference": "ENT-2026-000001",
        "type": "domain",
        "safe_label": "malicious-phish[.]com",
        "report_count": 5,
        "observation_count": 12
      }
    ]
  }
  ```

---

### 3.3 `POST /entities/merge` — Transactional Entity Merge
- **Request Body:**
  ```json
  {
    "source_entity_id": "uuid-subsumed",
    "target_entity_id": "uuid-survivor",
    "rationale": "Analyst confirmed domain alias belongs to identical threat actor."
  }
  ```
- **Response (200 OK):** Detailed dossier of the surviving entity with merged counts and updated relationships.

---

### 3.4 `GET /paths` — Shortest Path Discovery
- **Query Parameters:**
  - `source` (string, required): UUID or `ENT-YYYY-XXXXXX` reference.
  - `target` (string, required): UUID or `ENT-YYYY-XXXXXX` reference.
  - `max_depth` (int, default `4`, max `5`): Maximum hops to evaluate.
- **Response (200 OK):**
  ```json
  {
    "found": true,
    "length": 2,
    "path_nodes": [...],
    "path_edges": [...],
    "narrative": "Path found with 2 hop(s): 'malicious-phish[.]com' (domain) -> 'VYUH-2026-000101' (incident) via observed_in_report -> '198.51.100.42' (ipv4) via observed_in_report."
  }
  ```
