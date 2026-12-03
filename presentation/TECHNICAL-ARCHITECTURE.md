# VYUH — Technical Architecture Overview

## 1. System Topology (Local-First Multi-Tier)
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS. `18` route entrypoints (`19/19` build pages including `/_not-found`) communicating with the backend via typed API clients (`frontend/src/lib/*Api.ts`).
- **Backend:** FastAPI (Python 3.12), async SQLAlchemy 2.0, Pydantic v2 schemas, Alembic migrations (`9c1d3e5f7a9b` head).
- **Database:** SQLite (`backend/vyuh_dev.db`) for zero-cost local development; PostgreSQL-compatible SQLAlchemy models and Alembic migrations for production deployment.
- **Storage:** Local encrypted evidence vault (`AES-256-GCM` authenticated encryption per artifact with per-file nonces and SHA-256 integrity digests).

## 2. Core Intelligence & Security Subsystems
1. **Authentication & RBAC (`app/services/security.py`, `app/api/routes/auth.py`):**
   - Argon2/bcrypt password hashing, JWT access/refresh tokens, CSRF double-submit/header validation, and strict role enforcement (`citizen`, `analyst`, `lead_analyst`, `administrator`).
   - Citizens can only view their own incidents, evidence, and handed-off guidance; analysts/leads access triage, ThreatGraph, Campaigns, Risk, External Intel, and Response Desk.
2. **Threat Scanner (`app/services/scanner.py`):**
   - Deterministic rule engine analyzing URLs (suspicious TLDs, lookalike domains, credential-harvesting paths, IP literals, obfuscation) and messages (urgency lures, KYC/UPI bait, shortened links).
3. **Incident Intake & Privacy Guard (`app/services/privacy_validator.py`, `app/models/incident.py`):**
   - Detects and redacts sensitive PII patterns before storage and enforces explicit reporter consent flags.
4. **Evidence Vault & Chain of Custody (`app/services/evidence_storage.py`, `app/models/evidence.py`):**
   - Encrypts uploaded evidence bytes with AES-256-GCM; records every action (ingest, view, verify, export) in an append-only `evidence_custody_events` ledger where each row stores `previous_event_hash` and `event_hash` (SHA-256).
5. **ThreatGraph Engine (`app/services/threatgraph_service.py`, `app/models/threatgraph.py`):**
   - Normalizes indicators into `GraphEntity` nodes (`domain`, `upi_id`, `email`, `phone`, `url`, `wallet`), links `EntityObservation` records to `IncidentReport`s, and computes typed `EntityRelationship` edges.
   - Generic infrastructure dampening flags shared commodity providers (e.g., `gmail.com`) so they do not create false-positive campaign pivots.
6. **Campaign Detection (`app/services/campaign_service.py`, `app/models/campaign.py`):**
   - Clusters incidents connected by high-specificity pivots into `Campaign` candidates with `CampaignCandidateExplanation` records citing exact rule identifiers and limitations. Analysts review, confirm, merge, or reject candidates.
7. **Deterministic Risk Engine (`app/services/risk_service.py`, `app/models/risk.py`):**
   - Produces `0–100` composite scores with `RiskFactorBreakdown` rows and deterministic SHA-256 input fingerprints.
8. **Opt-In External Intelligence (`app/services/external_intel_service.py`):**
   - Strictly opt-in, manual-trigger enrichment with SSRF protection (blocking loopback, link-local, RFC1918 private ranges, and DNS-rebinding), rate limiting, and local TTL caching.
9. **Response Desk (`app/services/response_service.py`, `app/models/response.py`):**
   - Manages `ResponseCase`, `ResponseTask`, `RemediationApproval` (requiring Lead Analyst approval for high-impact actions), `ManualActionLog`, and `VictimGuidanceRecord`. No automated external takedowns or blocking are executed.
