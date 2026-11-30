# VYUH Evidence Storage Abstraction

**Component:** `EvidenceStorageManager` (`backend/app/services/evidence_storage.py`)  
**Design:** Local-First, Zero-Cloud-Dependency, AES-256-GCM Encrypted at Rest  

---

## 1. Storage Design & Constraints

VYUH operates under a strict **₹0 budget, local-first** constraint on macOS Apple Silicon hardware. The system intentionally avoids proprietary cloud object storage SDKs (AWS S3, Google Cloud Storage, Azure Blob) while maintaining production-grade authenticated encryption.

### Core Principles:
- **Zero Plaintext at Rest:** File contents written to disk are strictly encrypted ciphertexts.
- **Authenticated Encryption:** AES-256-GCM provides both confidentiality and tamper detection via a 16-byte authentication tag.
- **Atomic Operations:** File writes use temporary files (`.tmp`) and atomic filesystem renames (`os.replace`) to prevent partially written artifacts upon system crashes.
- **POSIX Permission Isolation:** Encrypted artifacts are persisted with `0o600` (read/write by owner process only).
- **Directory Sharding:** Files are organized into two-character reference prefix subdirectories (e.g. `ev20/EV-2026-X8K9M2.enc`) to avoid large single-directory filesystem bottlenecks.

---

## 2. Cryptographic Key Management

The encryption key is derived using standardized PBKDF2:

```python
kdf = PBKDF2HMAC(
    algorithm=hashes.SHA256(),
    length=32,  # 256 bits
    salt=b"vyuh_evidence_vault_salt_v1",
    iterations=100_000,
)
key = kdf.derive(settings.SECRET_KEY.encode("utf-8"))
```

- When `EVIDENCE_ENCRYPTION_KEY` is explicitly provided in `.env`, the system verifies that it is a 32-byte key (either raw 32 bytes or 64-character hex).
- If omitted in development, a deterministic 256-bit key is derived from the application `SECRET_KEY`.

---

## 3. Wire & Disk Storage Format

The encrypted payload stored in `.enc` files adheres to the standard authenticated AEAD format:

```
+------------------+----------------------------------+-------------------+
| 12-byte Nonce/IV | Variable Length Ciphertext       | 16-byte GCM Tag   |
+------------------+----------------------------------+-------------------+
```

- **Random Nonce:** 12 cryptographically secure random bytes generated via `os.urandom(12)` for every write. Re-saving identical plaintext produces completely distinct ciphertext.
- **Tag Validation:** If any bit of the stored ciphertext or tag is modified, `decrypt_bytes` raises `EvidenceDecryptionError`, immediately flagging the storage artifact as compromised.

---

## 4. Directory Traversal Safeguards

All path resolutions pass through `_get_safe_path`:

```python
def _get_safe_path(self, relative_path: str) -> Path:
    cleaned = os.path.normpath(relative_path).lstrip("/\\")
    resolved = (self.base_dir / cleaned).resolve()
    if not str(resolved).startswith(str(self.base_dir)):
        raise EvidenceStorageError("Path traversal detected in evidence storage path")
    return resolved
```

Attempts to break out of `base_dir` using relative dot-dot notation (`../../etc/passwd`) are blocked with a fatal storage error.
