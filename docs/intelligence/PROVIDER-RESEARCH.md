# VYUH Phase 9 — External Threat Intelligence Provider Research

**Research Date:** 2026-12-02  
**Budget:** ₹0 (Free/Community Tiers Only)  
**Policy:** Verified official APIs, header-based authentication, HTTPS only, privacy-preserving opt-in lookups.

---

## 1. Selected Providers (Verified & Implemented)

| Provider | Official API Endpoint | Free Access & Auth | Supported Types | Rate Limits & Freshness | Terms & Privacy Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **URLhaus (abuse.ch)** | `https://urlhaus-api.abuse.ch/v1/` | Free Community API (`Auth-Key` header via `https://auth.abuse.ch/`). | `url`, `domain`, `md5`, `sha256` | Fair use policy (throttle $\le 10$ req/s). Dumps/updates every 5 min. | Non-commercial/research/incident response free. Commercial requires paid tier. Queried indicators may be logged by abuse.ch. |
| **ThreatFox (abuse.ch)** | `https://threatfox-api.abuse.ch/api/v1/` | Free Community API (`Auth-Key` header via `https://auth.abuse.ch/`). | `url`, `domain`, `ipv4`, `ipv6`, `md5`, `sha256` | Fair use policy (`429` on hammering). IOCs expire after 6 months to prevent stale FPs. | Community-driven defense & research free; commercial tier required for enterprise automation. |
| **AbuseIPDB (v2)** | `https://api.abuseipdb.com/api/v2/check` | Free Individual Account (`Key` header via `https://www.abuseipdb.com/`). | `ipv4`, `ipv6` | **1,000 requests/day** for IP checks. | HTTPS + JSON only. Strict no-PII policy; queried IPs logged against quota. |

---

## 2. Evaluated & Deferred / Excluded Providers

- **OpenPhish Community Feed:** Provides a 12-hour batch `.txt` feed (`https://openphish.com/feed.txt`) with **no online per-indicator lookup API** for free users, and explicitly prohibits baking the free feed into default product settings or commercial operations. Deferred.
- **Google Safe Browsing / Commercial Feeds (VirusTotal, Recorded Future):** Excluded due to API billing/quota restrictions or commercial-tier requirements incompatible with VYUH's ₹0 local-first design.

---

## 3. Selection Rationale

1. **Full Indicator Coverage at ₹0:** Together, URLhaus, ThreatFox, and AbuseIPDB cover URLs, Domains, IPv4, IPv6, and File Hashes (MD5/SHA-256) using official JSON/HTTPS REST APIs.
2. **Header-Based Auth:** All three accept API keys in HTTP headers (`Auth-Key`, `Key`), never in URL query strings.
3. **Graceful Offline/Unconfigured Operation:** When API keys are absent or integrations are disabled (default), VYUH operates 100% locally with zero errors.
