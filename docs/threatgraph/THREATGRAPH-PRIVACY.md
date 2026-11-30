# ThreatGraph Privacy, Data Protection & Sensitive Data Exclusion
**Privacy Architecture, PII Safeguards, and Legal-Forensic Boundaries**
*Phase 6 Specification*

---

## 1. Overview & Privacy Principles

ThreatGraph connects infrastructure and threat indicators to combat digital fraud. However, fraud incidents frequently involve highly sensitive personal information, banking credentials, and citizen identity documents.

VYUH enforces strict privacy boundaries to ensure ThreatGraph remains an infrastructure threat intelligence graph rather than a citizen surveillance database.

---

## 2. Sensitive Data Exclusion Engine

Before any string or indicator is evaluated for entity resolution, it passes through `is_sensitive_data()` in `app.services.entity_normalization`. If any indicator matches sensitive criteria, it is **strictly rejected and excluded from the graph**.

### 2.1 Prohibited Data Categories

| Prohibited Category | Detection Pattern | Enforcement Action |
|---|---|---|
| **One-Time Passwords (OTPs)** | Keywords (`otp`, `pin`, `mpin`, `passcode`, `secret`) followed by 3–32 alphanumerics | Blocked & Discarded |
| **Payment Card Numbers (PAN)** | 13–19 consecutive digits passing Luhn check algorithm | Blocked & Discarded |
| **Card Verification Values (CVV)** | Keywords `cvv`, `cvv2`, `security code` followed by 3–4 digits | Blocked & Discarded |
| **National ID (Aadhaar)** | 12-digit Indian national identity numbers with valid digit distribution | Blocked & Discarded |
| **Banking Passwords / PINs** | Cleartext password or credential tokens | Blocked & Discarded |

---

## 3. PII Handling & Indicator Defanging

Observable indicators that represent legitimate malicious infrastructure (e.g., a phone number used by a fraudster or a phishing domain) are defanged to prevent accidental execution:
- Domains: `malicious-site[.]com`
- IPs: `198[.]51[.]100[.]42`
- URLs: `hxxps://bank-update[.]in/login`
- Emails: `support[@]fake-service[.]com`

Raw values are only accessible to authorized cybersecurity analysts within protected audit-logged environments.

---

## 4. Access Control & Citizen Isolation

1. **Global Graph Shield:** Citizens possess zero access to ThreatGraph endpoints (`/api/v1/analyst/threatgraph/*`). Any citizen session attempting to reach these endpoints receives an immediate `403 Forbidden` response.
2. **Horizontal Incident Isolation:** Citizens can only view indicators directly associated with their own reported incident. They cannot browse, search, or traverse other citizens' reports or entities.
3. **Analyst Auditability:** Every analyst action on ThreatGraph (searching entities, expanding nodes, creating relationships, confirming/dismissing links, and merging entities) creates an immutable record in the `audit_logs` table.

---

## 5. Responsible Attribution Standards

In Phase 6, ThreatGraph strictly limits classifications to **observable entities and factual infrastructure relationships**.
- The graph **does NOT** automatically label clusters as "criminal syndicates" or "fraud rings".
- The graph **does NOT** assign criminal guilt or legal attribution to real individuals.
- Relationships reflect empirical observations (e.g., `"Domain hosted on IP"`, `"Phone number listed in report"`), preserving objective forensic standards for court admissibility.
