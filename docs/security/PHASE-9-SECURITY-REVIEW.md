# VYUH Phase 9 — Security Review

- **SSRF & Redirect Prevention (`http_client.py`):** HTTPS-only, strict hostname allowlist (`urlhaus-api.abuse.ch`, `threatfox-api.abuse.ch`, `api.abuseipdb.com`), `follow_redirects=False`, TLS verification enabled, 10s timeout, 1 MB max response size.
- **Credential Isolation:** API keys (`URLHAUS_AUTH_KEY`, `THREATFOX_AUTH_KEY`, `ABUSEIPDB_API_KEY`) are read only from backend environment settings, sent via HTTP headers (`Auth-Key`, `Key`), never logged, and never returned in API responses.
- **Audit Trail:** Provider toggles, executed lookups, analyst reviews, and cache invalidations are recorded in `audit_logs`.
