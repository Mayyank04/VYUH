# VYUH Campaign REST API Reference
**Analyst Clustered Threat Intelligence Endpoints**
*Base Path: `/api/v1/analyst/campaigns`*

---

## 1. Authentication & Authorization

All endpoints require an authenticated JWT Bearer session representing an `analyst` or `administrator` role. Requests from users with the `citizen` role are rejected with `403 Forbidden`.

---

## 2. Endpoints Summary

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/stats` | Operational telemetry and candidate generation metrics |
| `GET` | `/` | Paginated search and filtering of campaign candidates |
| `GET` | `/detection-runs` | Chronological audit logs of campaign detection executions |
| `GET` | `/{campaign_id_or_ref}` | Comprehensive campaign dossier with memberships and explanations |
| `GET` | `/{campaign_id}/graph` | Interactive SVG-ready cluster graph layout |
| `POST` | `/detect` | Manually trigger deterministic campaign detection run |
| `POST` | `/{campaign_id}/review` | Transition campaign lifecycle status with mandatory rationale |
| `POST` | `/{campaign_id}/incidents` | Manually associate an incident report with a campaign |
| `DELETE`| `/{campaign_id}/incidents/{incident_id}` | Manually disassociate an incident report with rationale |
| `POST` | `/split` | Split selected incidents into a new candidate cluster |
| `POST` | `/merge` | Merge a source campaign cluster into a surviving target |

---

## 3. Sample Payloads & Responses

### 3.1 `GET /stats` — Telemetry Response
```json
{
  "total_campaigns": 12,
  "active_candidates": 7,
  "confirmed_campaigns": 3,
  "under_review": 1,
  "rejected_candidates": 1,
  "monitored_campaigns": 2,
  "total_graphed_incidents": 28,
  "latest_detection_run": {
    "run_reference": "RUN-2026-000101",
    "status": "completed",
    "completed_at": "2026-11-30T22:00:00Z",
    "duration_seconds": 0.42,
    "candidates_generated": 4,
    "groups_rejected_by_rules": 2
  }
}
```

### 3.2 `POST /{campaign_id}/review` — Review Request
```json
{
  "new_status": "confirmed",
  "rationale": "Analyst verified identical payment routing across multiple corroborated complaints."
}
```
