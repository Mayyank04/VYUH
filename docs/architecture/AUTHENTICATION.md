# VYUH — Authentication & Session Architecture

**Status:** Phase 2 Operational  
**Standard:** OWASP Application Security Verification Standard (ASVS) Level 2 Aligned  

---

## 1. Threat Model & Architectural Choices

### Why Server-Side Sessions Over JWTs in `localStorage`:
| Dimension | JWT in `localStorage` | VYUH Server-Side Session (HttpOnly Cookie) |
| :--- | :--- | :--- |
| **XSS Vulnerability** | Critical; any script injection steals the bearer token. | **Protected;** JavaScript cannot read `HttpOnly` cookies. |
| **Instant Revocation** | Difficult/Impossible without global token blocklists. | **Immediate;** updating `revoked_at` in DB instantly terminates access. |
| **Session Fixation** | High risk if token is static. | **Mitigated;** token is rotated upon every login and privilege change. |
| **Database Compromise** | Exposure of signature key validates any forged token. | **Mitigated;** DB stores only SHA-256 hashes of session tokens. |

---

## 2. Password Security (Argon2id)

VYUH utilizes **Argon2id** (the winner of the Password Hashing Competition) configured via `argon2-cffi`:
- **Algorithm:** Argon2id (`Type.ID`)
- **Time Cost:** `3` iterations
- **Memory Cost:** `65,536` KiB (64 MiB)
- **Parallelism:** `4` threads
- **Salt:** 16 bytes of cryptographically secure random entropy generated automatically per password.

### Validation Rules:
- Minimum length: 8 characters (allows long passphrases).
- Maximum length: 128 characters (prevents computational DoS attacks).
- No arbitrary complexity restrictions that decrease memorability.
- Constant-time verification prevents timing attacks.
- Passwords are never logged, echoed, or included in serialized API representations.

---

## 3. Session Lifecycle & Token Management

```mermaid
sequenceDiagram
    autonumber
    actor Client as Operator / Browser
    participant API as FastAPI Backend
    participant DB as PostgreSQL / SQLite

    Note over Client,API: User Registration or Login
    Client->>API: POST /api/v1/auth/login {email, password}
    API->>API: Rate limit check (Max 15 attempts / min)
    API->>DB: Query User by normalized_email
    API->>API: Argon2id verify_password(password, user.password_hash)
    API->>API: Generate raw token secrets.token_urlsafe(32)
    API->>API: Compute token_hash = sha256(raw_token)
    API->>DB: Insert UserSession {user_id, token_hash, expires_at: +7d}
    API->>DB: Record AuditLog "auth.login"
    API-->>Client: Set-Cookie: vyuh_session=raw_token; HttpOnly; SameSite=Lax<br/>Set-Cookie: vyuh_csrf=token; SameSite=Lax<br/>200 OK {user}

    Note over Client,API: Authenticated Request
    Client->>API: GET /api/v1/auth/me (Cookie: vyuh_session=raw_token)
    API->>API: Compute token_hash = sha256(raw_token)
    API->>DB: Lookup UserSession where token_hash & unrevoked & unexpired
    API->>DB: Touch last_seen_at = now()
    API-->>Client: 200 OK {user}

    Note over Client,API: Logout & Revocation
    Client->>API: POST /api/v1/auth/logout (Header: X-CSRF-Token)
    API->>DB: Update UserSession SET revoked_at = now()
    API->>DB: Record AuditLog "auth.logout"
    API-->>Client: Set-Cookie: vyuh_session=""; Max-Age=0<br/>200 OK {message: "Logged out"}
```

---

## 4. Anti-CSRF Protocol

Because authentication relies on ambient browser cookies, all state-changing operations (`POST`, `PUT`, `DELETE`, `PATCH`) are protected against Cross-Site Request Forgery:
1. Upon login or registration, the server issues a `vyuh_csrf` cookie with `HttpOnly=False`.
2. Frontend requests read this token and transmit it in the custom `X-CSRF-Token` header.
3. The backend middleware verifies that `X-CSRF-Token` matches the `vyuh_csrf` cookie using constant-time comparison `secrets.compare_digest`.
4. CORS origin validation explicitly restricts permitted origins to `http://localhost:3000` in development.
