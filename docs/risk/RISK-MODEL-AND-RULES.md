# VYUH Phase 8 — Risk Model, Scoring Rules, Confidence, Urgency & Override Policy

**Engine Version:** `v1.0.0`  
**Scope:** Incidents, ThreatGraph Entities, and Campaign Clusters

---

## 1. Scoring Dimensions & Weight Justification

VYUH computes a bounded `[0, 100]` composite score from four orthogonal dimensions:

| Dimension | Weight | Rationale |
| :--- | :---: | :--- |
| **Threat Severity** | **40%** | Primary technical & behavioral indicator seriousness (incident category baseline + static Threat Scanner score + high-specificity IOCs). |
| **Impact** | **25%** | Real-world harm: reported financial loss, account compromise, and personal data exposure, minus recovery mitigation. Unverified reported impact is capped at `55`. |
| **Exposure** | **20%** | Cross-incident spread across non-generic ThreatGraph entities and confirmed campaigns. Generic infrastructure contributes `0`. |
| **Corroboration** | **15%** | Independent verification from SHA-256 verified evidence, scanner heuristics ($\ge 40$), and formal analyst review. |

---

## 2. Single-Source-of-Truth Risk Bands

Centralized in `backend/app/services/risk_rules.py` (`RiskRules.determine_risk_band`) and shared with the Phase 3 Threat Scanner:

- **80–100:** `critical`
- **60–79:** `high`
- **40–59:** `moderate`
- **20–39:** `low`
- **0–19:** `informational`

---

## 3. Confidence vs. Urgency (Strict Separation)

- **Confidence (`0.05–0.98`, `low` / `medium` / `high`):** Measures reliability of available evidence (verified artifacts, high-specificity IOCs, scanner corroboration, analyst review). Compromised evidence integrity reduces confidence (`-0.25`). Low confidence never implies safety.
- **Urgency (`0–100`, `low` / `moderate` / `high` / `critical`):** Measures triage time sensitivity (`ongoing=True`, submission recency $\le 24\text{h}$, unrecovered financial loss, active account compromise, `escalated` status). `resolved` / `closed` incidents are capped at `20` (`low` urgency).

---

## 4. Safeguards & False-Positive Resistance

1. **Uncorroborated Ceiling (`59`):** Incidents with 0 verified evidence, no scanner signal $\ge 40$, no high-specificity IOC, and no confirmed campaign are capped at `59` (`moderate`).
2. **Generic Infrastructure Cap (`19`):** Public email providers (`gmail.com`), URL shorteners (`bit.ly`), public DNS/CDN IPs (`8.8.8.8`, `1.1.1.1`), messaging roots, and brand-only entities contribute `0` to exposure and are capped at `19` (`informational`).
3. **Campaign Caps:** `rejected` campaigns are capped at `19` (`informational`) and contribute `0` to member incidents; `candidate` campaigns are capped at `+5` exposure for incidents and `69` (`high`) overall.

---

## 5. Analyst Override Policy & Synchronization

- Analysts may override the effective risk band with a mandatory rationale ($\ge 10$ characters), or flag an assessment as `disputed`.
- Overrides **never** mutate `composite_score` or engine `risk_band`. Both `ENGINE ASSESSMENT` and `ANALYST OVERRIDE` remain visible and auditable in `risk_overrides` and `audit_logs`.
- Reassessment is idempotent via SHA-256 `input_fingerprint`: identical inputs do not write duplicate `risk_assessment_history` rows.
