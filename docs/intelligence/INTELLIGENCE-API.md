# VYUH Phase 9 — External Intelligence API Reference

All endpoints are mounted under `/api/v1/analyst/intelligence` and enforce `require_analyst` (`403 Forbidden` for citizens, `401 Unauthorized` for unauthenticated callers).

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/telemetry` | Global opt-in state, configured/enabled provider counts, lookup count, cache hit rate. |
| `GET` | `/providers` | Provider metadata, free-tier terms, rate limits, privacy disclosures, and status (zero secrets). |
| `POST` | `/providers/{provider_id}/toggle` | Enable/disable a configured provider locally (rejects unconfigured providers). |
| `POST` | `/preview` | Local-only privacy validation and safe URL transformation preview (no external calls). |
| `POST` | `/lookup` | Executes consented, privacy-validated external lookup across selected providers (rate-limited). |
| `GET` | `/lookups` | Paginated history of executed external intelligence lookups. |
| `GET` | `/lookups/{lookup_id}` | Detailed lookup dossier with per-provider verdicts, disagreement flag, and review status. |
| `POST` | `/lookups/{lookup_id}/review` | Separate analyst review (`acknowledge`, `relevant`, `irrelevant`, `dispute`, `dismiss`, `reopen`). |
| `POST` | `/cache/invalidate` | Clears local TTL cache entries globally or for a specific provider. |
