# VYUH Security Remediation Log

| Finding ID | Root Cause | Fix Implemented | Files Changed | Regression Test |
|---|---|---|---|---|
| SEC-01 | `get_client_ip` trusted `X-Forwarded-For` unconditionally, enabling rate-limit bypass. | Added `TRUST_PROXY_HEADERS: bool = False` in `Settings`; ignore `X-Forwarded-For` unless explicitly enabled behind a trusted proxy. | `backend/app/core/config.py`, `backend/app/services/rate_limiter.py` | `test_xff_spoofing_ignored_when_trust_proxy_headers_disabled` |
| SEC-02 | Public `/scanner/analyze/*`, `POST /reports`, and `POST /reports/{id}/evidence` had no rate limiting. | Added `SCANNER_RATE_LIMIT_PER_MINUTE` (`60`) and `UPLOAD_RATE_LIMIT_PER_MINUTE` (`30`) enforcement on all 3 routers. | `backend/app/api/v1/scanner.py`, `incidents.py`, `evidence.py` | `test_public_scanner_rate_limiting_enforced` |
| SEC-03 | Outbound `SecureIntelHttpClient` checked hostname allowlist but not resolved IP addresses against private/loopback ranges. | Added `SecureIntelHttpClient.validate_resolved_ip` using `socket.getaddrinfo` + `ipaddress` before `httpx.AsyncClient` requests. | `backend/app/intelligence/http_client.py` | `test_ssrf_dns_rebinding_blocks_private_and_loopback_ips` |
