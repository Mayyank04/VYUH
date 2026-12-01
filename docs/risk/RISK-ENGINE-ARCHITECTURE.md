# VYUH Phase 8 — Risk Engine Architecture & Design Decisions

**Version:** `v1.0.0`  
**Status:** Authoritative Design Document (Phase 8A)  
**Scope:** Local-first, deterministic, explainable composite risk assessment for Incidents, ThreatGraph Entities, and Campaigns.

---

## 1. Repository Audit Findings

Before designing Phase 8, an audit of Phases 1–7 identified the following existing risk-related fields and scoring mechanisms:

| Module | Existing Mechanism / Field | Status in Phase 8 |
| :--- | :--- | :--- |
| **Threat Scanner (Phase 3)** | `ScoringEngine.determine_risk_level(score)` mapping `[0–19: informational, 20–39: low, 40–59: moderate, 60–79: high, 80–100: critical]` | **Reused as Single Source of Truth.** Phase 8 adopts these exact 5 risk bands and thresholds. |
| **Incident Reporting (Phase 4)** | `IncidentReport.priority` (`low`, `normal`, `high`, `urgent`) & `PriorityClassifier` | **Preserved.** Priority remains the triage workflow field; Phase 8 adds structured Risk Assessment + Urgency without deleting `priority`. |
| **Evidence Vault (Phase 5)** | `EvidenceItem.integrity_status` (`unverified`, `verified`, `compromised`) | **Consumed.** Verified evidence increases assessment confidence and corroboration; compromised evidence reduces confidence. |
| **ThreatGraph (Phase 6)** | `GraphEntity.risk_score` (integer, previously initialized to `0`) | **Populated & Synchronized.** Entity risk assessments compute and persist bounded `[0, 100]` scores into `GraphEntity.risk_score` and full `RiskAssessment` records. |
| **Campaign Detection (Phase 7)** | `CampaignRulesEngine.is_generic_infrastructure()`, `Campaign.status`, `Campaign.confidence_level` | **Reused.** Generic infrastructure policy (Gmail, Bitly, public DNS/CDN, messaging roots) is reused directly so weak indicators never inflate risk. |

---

## 2. Multi-Dimensional Risk Model

Phase 8 separates **Threat Severity**, **Exposure**, **Impact**, **Confidence**, and **Urgency** so analysts can distinguish a severe-but-unverified report from a corroborated high-impact campaign:

1. **Threat Severity (`0–100`):** Intrinsic seriousness of the reported behavior (e.g., `digital_arrest`, `account_takeover`, `upi_payment_fraud`, `phishing`), Threat Scanner heuristic score, and high-specificity technical indicators.
2. **Exposure (`0–100`):** Real, observed spread across non-generic ThreatGraph entities, linked incidents, and independent observations. Zero synthetic or extrapolated victim counts.
3. **Impact (`0–100`):** Explicitly separates **Reported Impact** (voluntary financial loss, account access affected, personal data exposed) from **Verified Impact** (corroborated by verified evidence). Uncorroborated claims are capped.
4. **Confidence (`0.0–1.0`, `low`/`medium`/`high`):** Reliability of the assessment based on verified evidence, indicator provenance, scanner corroboration, and analyst review — penalized by missing information or compromised evidence.
5. **Urgency (`0–100`, `low`/`moderate`/`high`/`critical`):** Time sensitivity for analyst action (`ongoing=True`, recent submission, unrecovered financial loss, active account compromise, non-closed status).

---

## 3. Composite Score Aggregation & Safeguards

For **Incidents**, the weighted composite score before safeguards is:

$$\text{Composite} = 0.40 \times \text{Severity} + 0.25 \times \text{Impact} + 0.20 \times \text{Exposure} + 0.15 \times \text{Corroboration}$$

### Documented Safeguards:
- **Uncorroborated Ceiling:** If an incident has 0 verified evidence items, no scanner signal $\ge 40$, and no high-specificity indicator, composite score is capped at **59 (`moderate`)**.
- **Generic Infrastructure Exclusion:** Shared consumer email providers (`gmail.com`), URL shorteners (`bit.ly`), public DNS/CDN IPs (`8.8.8.8`, `1.1.1.1`), messaging roots, and brand-only nodes contribute **0** to exposure/severity.
- **Campaign Status Guard:** `rejected` campaigns contribute **0**; `candidate` campaigns are capped at `+5` exposure and cannot elevate an incident to `critical`.
- **Entity & Campaign Bounds:** Graph traversal is strictly bounded (max 25 linked incidents per entity, no recursive propagation across hops). Generic entities are capped at **19 (`informational`)**.

---

## 4. Privacy, Limitations & Non-Attribution

- **No External Calls:** 100% local deterministic evaluation; no VirusTotal or external feeds.
- **No Legal Attribution:** Scores represent technical and operational triage priority only — never proof of fraud, guilt, or criminal attribution.
- **RBAC Isolation:** Citizens cannot access analyst-only calculation traces, internal overrides, or entity/campaign risk dossiers.
