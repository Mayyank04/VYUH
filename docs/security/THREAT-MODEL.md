# VYUH Phase 11 — STRIDE Threat Model

| Category | Asset / Entry Point | Threat Scenario | Existing Control & Phase 11 Hardening | Residual Risk |
| :--- | :--- | :--- | :--- | :--- |
| **Spoofing** | Session / Auth (`/api/v1/auth/login`) | Credential stuffing or session fixation | Argon2id (`t=3, m=64MB, p=4`), SHA-256 hashed 256-bit tokens, IP rate limiting, session rotation helper. | Single-process in-memory rate limiter (no Redis). |
| **Tampering** | Evidence Vault & Custody Ledger | Ciphertext tampering or path traversal | AES-256-GCM authenticated encryption, SHA-256 hash chain, `Path.is_relative_to()` (**FINDING-05 fixed**). | Physical SSD wear-leveling prevents guaranteed hardware erasure on `unlink()`. |
| **Tampering** | State-changing Analyst APIs | Cross-Site Request Forgery (CSRF) | `verify_csrf_protection` added to all Phase 6–10 routers (**FINDING-01 fixed**). | Low (double-submit cookie + `SameSite=lax`). |
| **Repudiation** | Response Approvals & Actions | Self-approval or approval replay | Non-self-approval enforced; expiration & single-use replay check added (**FINDING-04 fixed**). | Low. |
| **Info Disclosure** | Response Cases & Incident Narratives | Cross-org BOLA or secret leakage in text | Org-scoped `list_response_cases` & `create_case` (**FINDING-02 fixed**); `DataMinimizer` regex fixed (**FINDING-07 fixed**). | Low. |
| **DoS** | Scanner / External Intel / Uploads | ReDoS, oversized uploads, SSRF | 10 MB upload cap, magic-byte validation, 10s HTTP timeout, 1 MB external payload cap, allowlisted hosts. | Single-worker local uvicorn concurrency limits. |
| **Elevation** | RBAC & Playbooks | Citizen accessing analyst/admin routes | Server-side `require_analyst` / `require_administrator` on all privileged routes. | Low. |
