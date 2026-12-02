# VYUH Phase 9 — Privacy, Consent, Cache & Integration Policy

1. **Default Disabled:** `EXTERNAL_INTEL_ENABLED=false` by default. No automatic lookups ever occur on page load, login, scanner execution, incident creation, ThreatGraph sync, campaign detection, or risk evaluation.
2. **Server-Side Consent Enforcement:** `POST /lookup` rejects `consent_confirmed=false`. If a URL was sanitized (credentials or sensitive query params stripped), `confirmed_sanitized_indicator` must match the sanitized URL.
3. **Sensitive Data Blocking:** Blocks OTPs, PINs, CVVs, card numbers, Aadhaar numbers, JWT/API keys, personal emails, private/loopback/reserved IPs, and internal `.local`/`.corp` hostnames.
4. **Local TTL Cache:** Normalized results are cached in `intelligence_cache_entries` (`urlhaus: 1h`, `threatfox: 2h`, `abuseipdb: 6h`) keyed by `(provider_id, indicator_type, sha256_hash)`. Never caches API keys.
5. **ThreatGraph & Risk Boundaries:** Malicious/suspicious lookups may append a provenance-tagged `EntityObservation` (`external_intelligence`) without auto-merging entities, mutating scanner scores, or auto-confirming campaigns.
