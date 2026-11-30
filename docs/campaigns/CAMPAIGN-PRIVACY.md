# VYUH Campaign Privacy, Data Protection & Attribution Boundaries
**Citizen Isolation, Data Minimization, and Non-Attribution Safeguards**
*Phase 7 Specification*

---

## 1. Overview & Privacy Principles

Campaign Intelligence links threat indicators across multiple citizen incident reports. Because fraud reports contain sensitive victim circumstances, VYUH enforces strict privacy and authorization controls to prevent intelligence leakage and unlawful citizen exposure.

---

## 2. RBAC & Citizen Isolation

1. **Complete Citizen Shield:** All endpoints under `/api/v1/analyst/campaigns/*` are restricted to `analyst` and `administrator` roles via the `require_analyst` FastAPI dependency.
2. **Rejection Verification:** Citizens attempting to query campaign lists, candidate dossiers, detection runs, or telemetry statistics receive an immediate `403 Forbidden`. Verified by automated test `test_campaign_rbac_citizen_forbidden`.
3. **Horizontal Isolation:** Citizens can only track the status of their own submitted report; they have zero visibility into other citizens' reports, shared clusters, or global campaign candidates.

---

## 3. Data Minimization & Credential Protection

1. **Sensitive Credential Exclusion:** Indicators containing OTPs, PINs, bank passwords, CVVs, full card numbers, or Aadhaar identity numbers are blocked during normalization and never ingested into campaign clusters.
2. **Defanged Observables:** Malicious domains, URLs, and IPs are defanged in storage and display (`evil[.]com`, `hxxps://...`) to prevent accidental user activation.
3. **Narrative Redaction:** Raw citizen narratives and personal identifying information are excluded from campaign candidate summaries and detection run logs.

---

## 4. Attribution Safeguards

In accordance with responsible cybersecurity intelligence standards:
- Campaign clusters represent **technical infrastructure correlations only**.
- The system **never automatically attributes** a campaign to a named citizen, organization, or individual.
- Campaign confirmation by an analyst is an **investigative hypothesis**, not a judicial determination of criminal guilt.
