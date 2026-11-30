# VYUH Evidence Vault Architecture

**Subsystem:** Secure Forensic Evidence Vault & Chain of Custody  
**Phase:** Phase 5 (Authoritative 12-Phase Roadmap)  
**Standard:** NIST SP 800-86 (Integrating Forensic Techniques into Incident Handling), ISO/IEC 27037  

---

## 1. Subsystem Overview

The **VYUH Evidence Vault** provides an immutable, privacy-conscious digital forensic repository designed to preserve digital artifacts submitted in citizen fraud reports and incident investigations. 

Unlike conventional file upload handlers, the Evidence Vault operates under strict forensic preservation requirements:
1. **Authenticated Ingestion:** Files undergo format whitelist verification and magic-byte inspection before touching permanent storage.
2. **Encrypted Storage at Rest:** Payloads are encrypted with authenticated AES-256-GCM prior to atomic disk persistence.
3. **Dual Provenance Cryptography:** Every artifact is hashed at ingestion (SHA-256) and verified continuously.
4. **Hash-Linked Chain of Custody:** Every lifecycle touchpoint (ingestion, preview, verification, metadata alteration, flag, deletion request, wipe) is recorded as an immutable, hash-linked milestone.
5. **Strict RBAC & Privacy Minimization:** Citizens maintain granular ownership and deletion request rights; analysts hold cross-incident verification and audit capabilities; raw binaries are defanged and safely streamed with security headers.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        EVIDENCE INGESTION PIPELINE                     │
├─────────────────┬───────────────────┬──────────────────┬───────────────┤
│ 1. INTAKE       │ 2. VALIDATION     │ 3. ENCRYPTION    │ 4. CUSTODY    │
│ UploadFile      │ Magic Bytes       │ AES-256-GCM      │ Sequence #    │
│ Quotas Check    │ MIME Signature    │ 12-byte IV       │ Prev Hash     │
│ Filename Clean  │ SVG / PE Blocked  │ Atomic .tmp Write│ Event Hash    │
│ Ref Generation  │ SHA-256 Digest    │ 0600 Permissions │ DB Milestone  │
└─────────────────┴───────────────────┴──────────────────┴───────────────┘
```

---

## 2. Ingestion Pipeline & Validation Gates

The ingestion pipeline enforces 6 deterministic security gates before an artifact is committed to storage:

1. **Quota Gate:**
   - Maximum 5 files per batch upload (`EVIDENCE_MAX_BATCH_FILES`).
   - Maximum 25 evidence artifacts per incident report (`EVIDENCE_MAX_PER_INCIDENT`).
   - Maximum 10 MB per file (`EVIDENCE_MAX_FILE_SIZE_BYTES`).
   - Maximum 100 MB per citizen user total storage ceiling (`EVIDENCE_MAX_STORAGE_PER_USER_BYTES`).

2. **Filename Sanitization Gate:**
   - Strips directory traversal sequences (`../`, `..\`, null bytes, control characters).
   - Retains extension, sanitizes base filename into safe alphanumeric format.
   - Generates opaque forensic reference code: `EV-YYYY-XXXXXX` (e.g. `EV-2026-A4F9K2`).

3. **Format Whitelist & Magic-Byte Verification Gate:**
   - Whitelist: `.png`, `.jpg`, `.jpeg`, `.webp`, `.pdf`, `.txt`, `.csv`, `.eml`.
   - Rejects file if magic bytes do not match declared extension (e.g., text or PE binary spoofed as `.png`).

4. **Malware & Active Content Block Gate:**
   - Explicitly blocks executables (PE `MZ`, ELF `\x7fELF`, Mach-O `\xfe\xed\xfa\xce`).
   - Explicitly blocks SVG files to prevent **Stored Cross-Site Scripting (XSS)**.
   - Explicitly blocks script payloads (`.sh`, `.bat`, `.cmd`, `.ps1`, `.vbs`, `.php`, `.py`).

5. **Cryptographic Fingerprinting Gate:**
   - Calculates canonical SHA-256 hash across the raw unencrypted file bytes.
   - Preserves SHA-256 in database record for continuous future integrity verifications.

6. **Encrypted Atomic Storage Gate:**
   - Generates unique 12-byte random nonce (`os.urandom(12)`).
   - Encrypts file payload using authenticated AES-256-GCM (`AESGCM`).
   - Atomically writes to partitioned filesystem path (`data/evidence/evXX/EV-YYYY-XXXXXX.enc`) via `.tmp` file and `os.replace` with strict `0o600` file permissions.

---

## 3. Trust Boundaries & Role-Based Access Control

| Identity / Role | Storage Access | Read / Preview | Integrity Check | Custody Log | Metadata Edit | Deletion |
|-----------------|----------------|----------------|-----------------|-------------|---------------|----------|
| **Citizen (Owner)** | Upload to owned report | Inline preview & download (owned) | View status | View status | Request deletion | Request deletion |
| **Citizen (Non-Owner)** | DENIED (403/404) | DENIED (403/404) | DENIED (403) | DENIED (403) | DENIED (403) | DENIED (403) |
| **Analyst** | Upload to any report | Full preview & download | Execute re-verification | Full sequential ledger | Update category / desc (with reason) | Flag / Unflag |
| **Administrator** | Full vault access | Full preview & download | Execute re-verification | Full sequential ledger | Full governance | Execute permanent forensic wipe |
