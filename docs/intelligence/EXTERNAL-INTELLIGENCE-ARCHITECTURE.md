# VYUH Phase 9 — External Intelligence Architecture

**Status:** Authoritative Design (Phase 9A)  
**Core Principle:** Privacy-first, opt-in, manual-trigger external enrichment. Never automatic.

---

## 1. Architectural Boundaries
- **Disabled by Default:** `EXTERNAL_INTEL_ENABLED=False` by default. No background jobs, no automatic lookups on login, scanner execution, incident creation, ThreatGraph sync, campaign detection, or risk evaluation.
- **Privacy Gate (`privacy.py`):** Blocks credentials, OTPs, PINs, CVVs, card numbers, Aadhaar numbers, private/loopback/reserved IPs, internal `.local`/`.corp` hostnames, URLs with embedded `user:pass@`, and sensitive query tokens (`token=`, `reset=`, `auth=`, `session=`, `key=`). Supports explicit analyst-confirmed safe URL sanitization (stripping sensitive query params) without silently pretending the original URL was sent.
- **Secure HTTP Client (`http_client.py`):** Enforces HTTPS-only, strict hostname allowlist (`urlhaus-api.abuse.ch`, `threatfox-api.abuse.ch`, `api.abuseipdb.com`), `follow_redirects=False` (no SSRF/unapproved redirects), TLS verification enabled, 10s connect/read timeout, 1 MB max response size, and zero API key logging.
- **Local Cache & Provenance:** Caches normalized results with provider-respectful TTLs (`urlhaus: 1h`, `threatfox: 2h`, `abuseipdb: 6h`), visibly distinguishing cache hits from live queries.
- **Provider Disagreement:** Preserves each provider's raw verdict alongside a normalized summary so conflicting verdicts (`malicious` vs `unknown`) are surfaced rather than flattened.
- **Bounded Integration:** External results are stored as distinct `IntelligenceLookup` / `IntelligenceResult` records and optional `EntityObservation` (`external_intelligence`) provenance—never mutating original scanner scores, incident narratives, or auto-confirming campaigns.
