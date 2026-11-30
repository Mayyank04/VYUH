# VYUH Phase 3 Security Architecture Review & Threat Model
**System:** VYUH Threat Intelligence Platform — Threat Scanner Subsystem  
**Date:** November 2026  
**Auditor:** Application Security Lead & Principal Software Architect  
**Review Status:** Approved for Deployment  

---

## 1. Threat Model & Adversarial Assumptions

In designing a threat scanner that accepts untrusted, hostile input from unknown parties, the application itself is the primary target of attack:

```
[Attacker / Malicious Input]
       │
       ├─► Attack Vector 1: SSRF / Infrastructure Probing (Inducing scanner to ping internal/target hosts)
       ├─► Attack Vector 2: ReDoS (Submitting pathological strings to lock CPU threads)
       ├─► Attack Vector 3: Memory Exhaustion (Submitting gigabyte payloads)
       ├─► Attack Vector 4: Stored XSS / Accidental Click Execution (Infecting analyst browsers)
       ├─► Attack Vector 5: Authorization Bypass (Viewing/deleting other operators' scans)
       └─► Attack Vector 6: CSRF (Cross-Site Request Forgery against scan history deletion)
```

---

## 2. Security Controls & Verifications

### 2.1 Complete Mitigation of SSRF & Target Discovery
- **Risk:** If a scanner makes HTTP requests or performs DNS lookups for scanned URLs, attackers can use the platform as an open SSRF proxy, or detect that an investigation is taking place.
- **Control:** The VYUH scanner contains **zero network libraries** (no `httpx`, no `requests`, no `urllib.request`, no `socket.gethostbyname`). URL handling is restricted strictly to string parsing via `urllib.parse.urlsplit`.
- **Verification:** Socket audit confirmed that no outbound connections are initiated during URL or message evaluation.

### 2.2 ReDoS Defense
- **Risk:** Regular expressions with catastrophic backtracking can cause 100% CPU utilization and Denial of Service.
- **Control:**
  - Strict input length limits enforced at the Pydantic boundary: URL max 4,096 chars, Message max 10,000 chars.
  - All regular expressions in `url_rules.py`, `message_rules.py`, and `indicator_extractor.py` were audited and confirmed free of polynomial or exponential backtracking patterns.
- **Verification:** Test suite verified deterministic evaluation times $< 5\text{ ms}$ on complex inputs.

### 2.3 Stored XSS & Safe Rendering Protection
- **Risk:** Attackers submit JavaScript payloads (e.g. `javascript:alert(1)` or HTML tags in URLs) hoping an analyst clicks or renders them raw in an admin dashboard.
- **Control:**
  - In `frontend/src/app/scanner/page.tsx`, extracted indicators are rendered purely as text nodes inside `<td>` tags with monospace font and `select-all` copy buttons.
  - **Zero `<a>` tags:** Suspicious links are **never** rendered as clickable hyperlinks.
- **Verification:** Unit test `tests/scanner_ui.test.tsx` explicitly checks:
  `expect(indicatorCell.closest("a")).toBeNull()`.

### 2.4 Data Privacy & Multi-Tenant Scan Ownership
- **Risk:** Citizen A runs a sensitive fraud scan (e.g., containing their phone number) and Citizen B attempts to access it by guessing or iterating the UUID.
- **Control:**
  - `ScanService.get_scan_by_id` enforces strict ownership: if `scan.user_id != current_user.id` and user role is not `analyst` or `administrator`, access is denied (HTTP 404).
  - `ScanService.delete_scan` similarly enforces that only the scan owner or an administrator can delete scan records.
  - User history query (`GET /api/v1/scanner/history`) filters strictly by `Scan.user_id == current_user.id`.
- **Verification:** Unit test `test_api_history_ownership_isolation` in `tests/test_scanner.py` confirmed that Citizen B receives HTTP 404 when attempting to access Citizen A's scan.

### 2.5 CSRF Defense
- All state-changing scanner endpoints (`POST /api/v1/scanner/analyze/*`, `DELETE /api/v1/scanner/history/*`) are protected by `verify_csrf_protection`, validating the `X-CSRF-Token` header against the `vyuh_csrf` cookie for cookie-authenticated browser sessions.

---

## 3. Residual Risk & Recommendations for Future Phases

1. **Local DNS Cache Check (Phase 9 Integration):** In future phases, if passive offline threat intelligence feeds (e.g., CIRCL, AbuseIPDB, local blocklists) are added, ensure they are queried strictly via local offline cache databases, never via live target lookups.
2. **File / Attachment Scanning (Phase 5 Evidence Vault):** When file uploads are added in Phase 5, enforce static hashing (SHA-256) and magic byte inspection in isolated sandboxes.
