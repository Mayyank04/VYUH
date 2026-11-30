# VYUH Cryptographic Chain of Custody

**Protocol:** Hash-Linked Append-Only Forensic Audit Ledger  
**Standard:** ISO/IEC 27037 (Guidelines for identification, collection, acquisition, and preservation of digital evidence)  

---

## 1. Concept & Integrity Model

In digital forensic investigations, legal defensibility and research credibility require proving that an evidence artifact has remained unchanged from the instant it was ingested. 

Traditional relational audit tables simply record rows with timestamps, leaving them vulnerable to direct database modification or row deletions. VYUH implements a **hash-linked append-only chain of custody** (analogous to a cryptographic blockchain ledger per evidence artifact).

```
[Genesis Hash: 00...00]
         │
         ▼
[Event 1: UPLOADED] ────────► event_hash_1 = SHA-256(Seq=1 | ID | Actor | Action | Time | PrevHash=00...00)
         │
         ▼
[Event 2: ATTACHED] ────────► event_hash_2 = SHA-256(Seq=2 | ID | Actor | Action | Time | PrevHash=event_hash_1)
         │
         ▼
[Event 3: VERIFIED] ────────► event_hash_3 = SHA-256(Seq=3 | ID | Actor | Action | Time | PrevHash=event_hash_2)
```

---

## 2. Canonical Hashing Specification

The event hash is computed strictly over a deterministic, canonical UTF-8 pipeline:

```
canonical = (
    f"{sequence_number}|"
    f"{evidence_id}|"
    f"{actor_id or 'system'}|"
    f"{actor_role}|"
    f"{action}|"
    f"{event_time_iso}|"
    f"{reason or ''}|"
    f"{previous_event_hash}|"
    f"{details_json or ''}"
)
event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
```

### Determinism Rules:
- **Timestamp Formatting:** Both write and verification paths pass through `_format_canonical_time(dt)` to eliminate timezone formatting anomalies across SQLite (naive) and PostgreSQL (timezone-aware).
- **Sorted Details:** JSON objects in `details` are serialized with `json.dumps(details, sort_keys=True)`.
- **Zero Pad Genesis:** Sequence 1 always enforces `previous_event_hash = "0" * 64`.

---

## 3. Automated Chain Verification Algorithm

When an analyst triggers `/api/v1/analyst/evidence/{id}/custody` or verifies the custody ledger in the UI:
1. All custody events for the given `evidence_id` are loaded in ascending `sequence_number` order.
2. The verification engine checks:
   - **Sequence Continuity:** `event.sequence_number == index + 1`. No skipped or reordered sequence numbers.
   - **Hash Linkage:** `event.previous_event_hash == expected_previous_hash`.
   - **Recalculated Hash Consistency:** Recomputes `event_hash` from the database fields and asserts `recalculated_hash == event.event_hash`.
3. If any check fails, `is_chain_intact` is set to `False`, and detailed diagnostic violation notices are logged into `issues`.

---

## 4. Custody Actions Spectrum

| Action | Description | Trigger |
|--------|-------------|---------|
| `uploaded` | Evidence artifact ingested and encrypted at rest | System / Citizen Upload |
| `attached_to_incident` | Linked to specific incident report | Ingestion Pipeline |
| `preview_requested` | In-browser visual inspection streamed | Citizen / Analyst |
| `downloaded` | Decrypted artifact downloaded | Citizen / Analyst |
| `verification_initiated` | Periodic or analyst-triggered integrity verification started | Analyst |
| `verification_completed` | SHA-256 byte-level hash matches ingestion record | Integrity Engine |
| `integrity_mismatch_detected` | Stored bytes do not match ingestion hash | Integrity Engine |
| `metadata_updated` | Categorization or description adjusted | Analyst (requires rationale) |
| `flagged` | Artifact flagged as suspicious, malicious, or quarantined | Analyst (requires rationale) |
| `unflagged` | Flag cleared and artifact restored | Analyst (requires rationale) |
| `deletion_requested` | Citizen requested data deletion | Citizen |
| `deletion_approved` | Analyst approved deletion request | Analyst |
| `deleted` | Encrypted file permanently wiped from storage | Analyst / Admin |
