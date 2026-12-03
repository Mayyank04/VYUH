# VYUH Phase 11 — Scanner, Graph, Campaign, Risk & External Intelligence Audit

- **Incident Data Minimization (Hardened — FINDING-07):** Fixed `DataMinimizer.RE_CVV_PIN` regex capture groups so OTPs, PINs, MPINs, CVVs, and passwords are scrubbed (`[REDACTED-SECRET]`) instead of echoed, achieving `6/6` redaction accuracy on synthetic tests.
- **Threat Scanner & Risk Engine (Independently Tested):** Zero-network static analysis; bounded `[0, 100]` composite risk scoring with 50/50 deterministic fingerprint reproducibility and uncorroborated caps.
- **Campaign & Generic Infrastructure (Independently Tested):** Generic infrastructure (`gmail.com`, `bit.ly`, `8.8.8.8`, `1.1.1.1`) excluded from clustering and capped at Informational (`<= 19`).
- **External Intelligence (Independently Tested):** Disabled by default; HTTPS-only allowlisted hosts (`urlhaus-api.abuse.ch`, `threatfox-api.abuse.ch`, `api.abuseipdb.com`), `follow_redirects=False`, server-side consent enforcement, and `ipaddress` classification. Note: URLhaus and ThreatFox share the abuse.ch ecosystem and are documented as correlated community feeds.
