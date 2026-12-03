# VYUH Phase 11 — Evidence Vault, Encryption & Integrity Audit

- **Upload Validation (Independently Tested):** Magic-byte and MIME verification rejects disguised executables (`MZ` header in `.png`) and SVG XSS vectors (`<svg onload=...>`), enforcing 10 MB per-file and 100 MB per-user quotas.
- **Path Traversal (Hardened — FINDING-05):** `_get_safe_path` upgraded from `str.startswith()` to `Path.is_relative_to(self.base_dir)` to eliminate sibling-directory prefix bypasses.
- **Encryption at Rest (Independently Tested):** AES-256-GCM with 12-byte `os.urandom(12)` nonces and `0o600` file permissions; bit-flipping ciphertext triggers `EvidenceDecryptionError`. When `EVIDENCE_ENCRYPTION_KEY` is unset, key derivation uses PBKDF2-HMAC-SHA256 (`100,000` iterations) from `SECRET_KEY`.
- **Forensic Erasure Limitation:** Application-level `unlink()` removes file references on the OS filesystem, which does not guarantee physical erasure on SSD wear-leveling or copy-on-write filesystems.
