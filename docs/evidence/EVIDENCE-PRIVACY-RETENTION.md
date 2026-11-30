# VYUH Evidence Privacy, Retention & Deletion Governance

**Standard:** GDPR Article 17 (Right to Erasure), India DPDP Act 2023, Data Minimization Principles  

---

## 1. Data Minimization & Citizen Rights

In digital fraud reporting, victims often inadvertently capture sensitive personal data (credit card CVVs, Aadhaar numbers, personal phone numbers, intimate family photos) when saving screenshots or email exports.

VYUH balances **forensic evidential integrity** with **fundamental citizen privacy**:
1. **Citizen Ownership:** Citizens maintain full visibility of all evidence artifacts they have uploaded to their reports.
2. **Right to Request Deletion:** Citizens can submit a formal deletion request with a stated rationale directly from the report detail view.
3. **Analyst Review & Verification:** To prevent fraudsters from destroying critical investigative evidence, deletion requests are queued for analyst review and governance approval.
4. **Permanent Forensic Wipe:** When deletion is approved and executed:
   - The encrypted file on disk (`.enc`) is unlinked and permanently scrubbed.
   - `storage_path` is cleared.
   - The database status transitions to `deleted` with a `deleted_at` timestamp.
   - The chain-of-custody ledger records an immutable `deleted` milestone with the justification, preserving audit defensibility while honoring citizen privacy rights.

---

## 2. Retention Schedules

| Classification | Active Retention | Review Interval | Deletion Protocol |
|----------------|------------------|-----------------|-------------------|
| **Active Investigation** | Indefinite until case resolved | 30 days | Preserved in encrypted vault |
| **Resolved Incidents** | 180 days post-resolution | 90 days | Retention review trigger |
| **Citizen Deletion Requested** | Queued for review | 48 hours | Analyst review & execution |
| **Quarantined Artifacts** | Quarantined immediately | 14 days | Defanged and isolated |

---

## 3. Privacy Safeguards in the UI

1. **Defanged Displays:** Indicators and filenames are displayed safely; defanged links are never rendered as active `<a href="...">` elements.
2. **Nosniff & Inline Previews:** Safe previews enforce `X-Content-Type-Options: nosniff` to prevent browser content sniffing.
3. **No Unauthenticated Previews:** Previews require active authenticated sessions and strict RBAC authorization checks.
