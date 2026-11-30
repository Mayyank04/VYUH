# VYUH Explainable Risk Scoring & Recommendation Model
**Module:** `backend/app/scanner/scoring.py`  
**Scale:** Bounded 0 – 100 Integer Scale  
**Governance:** Deterministic, Transparent, Audit-Traceable, Zero Black-Box LLM Dependence  

---

## 1. Principles of Explainable Scoring

In critical cybersecurity and threat intelligence workflows, **black-box arbitrary numbers destroy analyst trust**. An operator must know exactly *why* an indicator received an 85/100, which specific rules fired, and how each finding contributed to the final score.

VYUH enforces three foundational mathematical properties:
1. **Traceability:** Every single point above 0 traces directly to an explicit `RuleResult` with a unique `rule_id`, severity tier, evidence snippet, and score contribution.
2. **Deterministic Reproducibility:** Running the scoring engine on the same findings always produces the exact same score, verdict, confidence, and recommendations.
3. **Category Capping:** To prevent false positives from runaway compounding (e.g. an unusually long URL triggering 5 minor structural length anomalies), each rule category is governed by a hard contribution ceiling.

---

## 2. Category Maximum Contribution Caps

```python
CATEGORY_CAPS = {
    "scheme": 40,                     # Malicious browser executable schemes
    "deception": 50,                  # Brand impersonation, userinfo abuse, homographs
    "credential_theft": 50,           # Overt OTP/PIN/Password harvesting
    "coercion": 40,                   # Account suspension, KYC expiry, power cut threats
    "impersonation": 45,              # Law enforcement, regulatory, bank staff spoofing
    "financial_pressure": 40,         # Unauthorized debit scare, fake refund
    "reward_lure": 40,                # Task scams, YouTube liking fraud, fake lottery
    "psychological_manipulation": 30, # Artificial urgency, tight deadlines
    "delivery_mechanism": 40,         # APK installation, link call-to-action
    "compound_analysis": 30,          # Coercion + Urgency + Link convergence
    "structural": 30,                 # Subdomain depth, length, port anomaly
    "obfuscation": 35,                # Double URL-encoding, hex sequences
    "reputation": 25,                 # Suspicious TLD heuristics
    "content": 25,                    # Sensitive path tokens
    "host": 35,                       # IP address literal host
}
```

---

## 3. Risk Tiers & Operational Verdicts

```
[0 ----------------- 19]  INFORMATIONAL  -->  NO_SIGNIFICANT_SIGNAL
[20 ---------------- 39]  LOW            -->  LOW_CONCERN
[40 ---------------- 59]  MODERATE       -->  SUSPICIOUS
[60 ---------------- 79]  HIGH           -->  HIGH_RISK
[80 --------------- 100]  CRITICAL       -->  CRITICAL_RISK
```

---

## 4. Confidence Evaluation Formula

Confidence is rated as `LOW`, `MEDIUM`, or `HIGH`:
- **`HIGH` Confidence:** Triggered when:
  - Any compound multi-signal rule matched (`compound_analysis` present); OR
  - Any `CRITICAL` severity finding fired (e.g., OTP harvesting, executable scheme); OR
  - At least two `HIGH` severity findings matched across different categories; OR
  - Total score is $\ge 60$ backed by at least two independent categories.
- **`MEDIUM` Confidence:** Triggered when:
  - At least one `HIGH` severity finding fired; OR
  - At least two `MODERATE` severity findings fired; OR
  - Score $\ge 30$ backed by two or more findings.
- **`LOW` Confidence:** Minor isolated anomalies (score $< 30$ or single low-severity finding).

---

## 5. Prioritized Action Guidance Generation

Mitigation guidance is dynamically generated based on triggered rule categories:
1. **Credential Safety:** Triggered if `credential_theft` fired. Alerts user never to transmit OTPs or PINs.
2. **Out-of-Band Verification:** Triggered if `impersonation` or `deception` fired. Instructs user to contact official bank branch or customer service printed on their physical debit/credit card.
3. **Malware Prevention:** Triggered if `delivery_mechanism` or `scheme` fired. Explicitly advises against downloading external `.apk` files or opening links in browsers.
4. **Digital Arrest Scams:** Triggered if `MSG-AUTHORITY-IMPERSONATION` fired. Informs citizen that police, courts, and CBI never interrogate or arrest citizens over WhatsApp video calls.
5. **Incident Escalation:** For `HIGH` or `CRITICAL` risk, provides national cybercrime reporting information (Helpline 1930 / cybercrime.gov.in in India).
