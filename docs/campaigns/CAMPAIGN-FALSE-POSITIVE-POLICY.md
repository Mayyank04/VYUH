# VYUH Campaign False-Positive Resistance Policy
**Generic Infrastructure Exclusions & Misleading Cluster Mitigations**
*Phase 7 Specification*

---

## 1. Overview & Threat Model

In cybersecurity graph intelligence, the single greatest threat to cluster fidelity is **Generic Infrastructure Contamination**. If a graph clustering algorithm blindly links incidents sharing a common public IP (e.g. Cloudflare CDN) or generic email domain (`gmail.com`), thousands of completely unrelated fraud reports will coalesce into a monolithic, misleading mega-cluster.

VYUH enforces a strict, multi-tiered False-Positive Resistance Policy to prevent spurious clustering.

---

## 2. Generic Infrastructure Exclusion Rules

### 2.1 Public Consumer Email Providers
- **Policy:** Email addresses under public consumer webmail domains (`gmail.com`, `yahoo.com`, `outlook.com`, `icloud.com`, etc.) are classified as `SignalSpecificity.GENERIC_INFRASTRUCTURE`.
- **Enforcement:** A shared generic email address is disqualified from acting as a campaign pivot entity.
- **Verification:** Verified by automated adversarial test `test_generic_infrastructure_rejection_rule` in `backend/tests/test_campaigns.py`.

### 2.2 Public URL Shorteners
- **Policy:** Redirect domains (`bit.ly`, `tinyurl.com`, `t.co`, `goo.gl`, etc.) are public utilities leveraged by benign users and threat actors alike.
- **Enforcement:** The shortener domain itself is classified as generic infrastructure. Only the fully resolved target destination URL/domain can qualify as an intelligence pivot.

### 2.3 Cloud Hosting & Public Resolver IPs
- **Policy:** Anycast resolvers (`8.8.8.8`, `1.1.1.1`, `9.9.9.9`) and shared multi-tenant cloud IP ranges cannot establish incident correlation.
- **Enforcement:** Raw IPs are restricted to `SignalSpecificity.LOW` and are rejected unless accompanied by corroborating Tier 1 identifiers (e.g., matching payment address or exact suspicious domain).

---

## 3. Report Co-Occurrence Boundaries

A single citizen fraud report often lists multiple unrelated indicators (e.g., an attacker's phone number alongside a legitimate bank URL or genuine payment app link).
- **Rule:** Pairwise `CO_OCCURS_IN_REPORT` edges connecting indicators within the same incident are treated as **supporting signals only**.
- **Enforcement:** Co-occurrence edges can never act as the sole bridge creating a cross-incident campaign candidate.
