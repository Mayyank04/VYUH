# Security Architecture

- **Authentication:** Argon2id password hashing, 256-bit random session tokens stored as SHA-256 hashes, `HttpOnly` cookies, and CSRF double-submit validation (`vyuh_csrf` + `X-CSRF-Token`).
- **Authorization:** Server-side RBAC (`citizen`, `analyst`, `administrator`) and organization-level isolation enforced in FastAPI dependencies and services.
- **Evidence Protection:** Extension & magic-byte validation, SVG/executable rejection, `AES-256-GCM` encryption at rest, path-traversal guards, and append-only SHA-256 hash-linked custody events.
- **Privacy & SSRF:** Automated card/Aadhaar redaction before persistence; external intelligence disabled by default and guarded against private-IP/DNS-rebinding SSRF.
