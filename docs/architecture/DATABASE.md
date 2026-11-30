# VYUH — Database Architecture Specification

**Status:** Phase 2 Operational  
**Engine:** PostgreSQL 16 (Production) & SQLite via aiosqlite (Unit Tests & Local Dev)  
**ORM:** SQLAlchemy 2.0 (Async)  
**Migrations:** Alembic  

---

## 1. Relational Schema Topology

VYUH's database architecture provides high-performance relational storage for identity governance, server-side sessions, multi-tenant organizations, and immutable security audit logs.

```mermaid
erDiagram
    USERS ||--o{ USER_SESSIONS : "owns"
    USERS ||--o{ ORGANIZATION_MEMBERSHIPS : "belongs_to"
    ORGANIZATIONS ||--o{ ORGANIZATION_MEMBERSHIPS : "contains"
    USERS ||--o{ AUDIT_LOGS : "acts_in"

    USERS {
        uuid id PK
        string email
        string normalized_email UK
        string password_hash
        string display_name
        string role
        string account_status
        timestamp created_at
        timestamp updated_at
        timestamp last_login_at
        timestamp deleted_at
    }

    ORGANIZATIONS {
        uuid id PK
        string name
        string organization_type
        string status
        timestamp created_at
        timestamp updated_at
    }

    ORGANIZATION_MEMBERSHIPS {
        uuid id PK
        uuid organization_id FK
        uuid user_id FK
        string role
        string status
        timestamp created_at
        timestamp updated_at
    }

    USER_SESSIONS {
        uuid id PK
        uuid user_id FK
        string session_token_hash UK
        timestamp created_at
        timestamp expires_at
        timestamp last_seen_at
        timestamp revoked_at
        string ip_address
        string user_agent
    }

    AUDIT_LOGS {
        uuid id PK
        uuid actor_id FK
        string event_type
        string target_id
        string outcome
        string details
        string ip_address
        string user_agent
        timestamp created_at
    }
```

---

## 2. Table Specifications & Index Design

### 2.1 `users`
Stores authenticated user accounts.
- `id` (UUID, Primary Key): Cryptographic UUIDv4 identifier.
- `email` (VARCHAR 255, NOT NULL): User-submitted contact email.
- `normalized_email` (VARCHAR 255, UNIQUE, INDEXED, NOT NULL): Lowercased, whitespace-trimmed, RFC-validated email for duplicate prevention.
- `password_hash` (VARCHAR 255, NOT NULL): Argon2id password hash with individual cryptographic salt. Plaintext is never stored.
- `role` (VARCHAR 32, INDEXED, NOT NULL): Hierarchical role (`citizen`, `analyst`, `administrator`).
- `account_status` (VARCHAR 32, INDEXED, NOT NULL): Account lifecycle state (`active`, `suspended`, `deactivated`).
- `created_at`, `updated_at` (TIMESTAMPTZ, NOT NULL): UTC audit timestamps.
- `last_login_at` (TIMESTAMPTZ, NULLABLE): Updated on successful session creation.
- `deleted_at` (TIMESTAMPTZ, NULLABLE): Soft-deletion marker for compliance and privacy retention.

### 2.2 `organizations` & `organization_memberships`
Foundations for future cross-agency and enterprise collaboration.
- Unique constraint on `(organization_id, user_id)` guarantees single membership per user per organization.
- Cascade deletion: Deleting an organization removes memberships; deleting a user removes memberships while preserving organization assets.

### 2.3 `user_sessions`
High-security server-side session registry.
- `session_token_hash` (VARCHAR 64, UNIQUE, INDEXED, NOT NULL): SHA-256 digest of the 256-bit URL-safe session token. Raw tokens are never stored in the database.
- `expires_at` (TIMESTAMPTZ, INDEXED, NOT NULL): Enforces strict 7-day session lifetimes.
- `revoked_at` (TIMESTAMPTZ, INDEXED, NULLABLE): Immediate invalidation timestamp upon logout or administrative revocation.

### 2.4 `audit_logs`
Security audit trail recording authentication attempts, privilege usage, and state modifications.
- Indexed by `event_type`, `created_at`, and `actor_id` for fast query performance during forensics analysis.

---

## 3. Migration Strategy

Alembic manages all schema changes in `backend/alembic/`.
- Automatic table creation (`create_all`) is strictly forbidden in production.
- Upgrades: `alembic upgrade head`
- Downgrades: `alembic downgrade -1`
- Async support is powered by `async_engine_from_config` and `greenlet`.
