# VYUH Campaign Detection Rules & Signal Specificity Specification
**Signal Taxonomy, Specificity Thresholds, and Candidate Formation Invariants**
*Phase 7 Specification*

---

## 1. Signal Specificity Taxonomy

VYUH classifies threat intelligence signals into four distinct diagnostic tiers:

| Tier | Signal Specificity | Eligible Entity Types | Diagnostic Significance |
|---|---|---|---|
| **Tier 1** | `HIGH` | `UPI_ID`, `CRYPTO_ADDRESS`, `DOMAIN` (non-generic), `URL` (exact path), `PHONE` | Direct, perpetrator-controlled transaction or contact channel. Strongly correlates related incidents. |
| **Tier 2** | `MODERATE` | `ORGANIZATION_BRAND`, `EMAIL` (custom domain), `MESSAGING_ACCOUNT` | Corroborating context indicating common victimology, brand targeting, or distinctive handle syntax. |
| **Tier 3** | `LOW` | `IPV4`, `IPV6` (non-CDN) | Public IP addresses that may be dynamically assigned, shared across cloud tenants, or behind proxy pools. |
| **Tier 4** | `GENERIC_INFRASTRUCTURE` | Public email (`gmail.com`), URL shorteners (`bit.ly`), CDN/Anycast IPs (`1.1.1.1`, `8.8.8.8`), Social platform roots (`t.me`, `wa.me`) | Shared infrastructure used by millions of legitimate users globally. **Strictly disqualified from acting as a campaign pivot.** |

---

## 2. Candidate Formation Invariants

A Campaign Candidate is formed if and only if all of the following invariants hold:

1. **Multi-Incident Invariant:** The candidate cluster must connect at least two ($\ge 2$) distinct, independent incident reports.
2. **High-Specificity Pivot Invariant:** The primary pivot connecting the incidents must have `SignalSpecificity.HIGH`.
3. **Temporal Invariant:** The incidents must fall within the configured evaluation window (default: 90 days).
4. **Anti-Co-occurrence Invariant:** Pairwise indicator co-occurrence within a single incident report can never form a cross-incident campaign candidate.
5. **Generic Infrastructure Disqualification:** Groups sharing only generic infrastructure (e.g., 50 unrelated reports sharing `gmail.com` or Cloudflare DNS) are **strictly rejected by rules** and tallied in `groups_rejected_by_rules`.

---

## 3. Candidate Confidence Rating

Campaign candidates receive an explainable confidence tier:
- `high`: Multiple independent reports ($\ge 3$) sharing a validated financial or domain identifier with compatible categories.
- `medium`: Two independent reports sharing a validated high-specificity identifier.
- `low`: Low-specificity infrastructure corroborated by multiple supporting signals.

Confidence scores represent investigative clustering confidence, **not legal certainty or probability of criminal guilt**.
