# VYUH Phase 8 — Analyst Risk Engine API Reference

All endpoints are mounted under `/api/v1/analyst/risk` and enforce `require_analyst` (`Analyst` or `Administrator`). Citizens receive `403 Forbidden`; unauthenticated callers receive `401 Unauthorized`.

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/telemetry` | Authentic incident coverage, band distribution, urgency, stale, and override counts. |
| `GET` | `/methodology` | Controlled disclosure of `engine_version`, weights, risk bands, safeguards, and limitations. |
| `GET` | `/assessments` | Paginated queue filterable by `subject_type`, `risk_band`, `urgency_level`, `is_stale`, `is_overridden`. |
| `POST` | `/reconcile` | Idempotent bounded reconciliation across incidents, entities, and campaigns (rate-limited). |
| `GET` | `/incidents/{incident_id}` | Fetch (or evaluate on demand) Incident `RiskAssessment`. |
| `POST` | `/incidents/{incident_id}/reassess` | Manual reassessment for an Incident (rate-limited, audit-logged). |
| `GET` | `/entities/{entity_id}` | Fetch (or evaluate on demand) GraphEntity `RiskAssessment`. |
| `POST` | `/entities/{entity_id}/reassess` | Manual reassessment for a GraphEntity. |
| `GET` | `/campaigns/{campaign_id}` | Fetch (or evaluate on demand) Campaign `RiskAssessment`. |
| `POST` | `/campaigns/{campaign_id}/reassess` | Manual reassessment for a Campaign. |
| `GET` | `/{subject_type}/{subject_id}/history` | Immutable score change timeline (`risk_assessment_history`). |
| `POST` | `/{subject_type}/{subject_id}/override` | Override effective risk band with mandatory rationale ($\ge 10$ chars). |
| `POST` | `/{subject_type}/{subject_id}/restore` | Restore engine-generated risk band with rationale. |
| `POST` | `/{subject_type}/{subject_id}/dispute` | Flag assessment as disputed for secondary review. |
| `GET` | `/{subject_type}/{subject_id}/overrides` | Immutable override/restoration ledger (`risk_overrides`). |
