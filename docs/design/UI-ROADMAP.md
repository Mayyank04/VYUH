# VYUH — UI Roadmap & Evolution Plan

**Date:** 2026-12-03  
**Status:** Phases 1–12 Complete (Final Competition Release)  
**Platform:** VYUH (Unified Digital Threat Intelligence & Protection Platform)  

---

## 1. Authoritative 12-Phase Roadmap Overview

This roadmap defines the visual, experiential, and architectural evolution of the VYUH platform across its 12 engineering phases. **Phase 5 is complete and operational.** Phases 6 through 12 are scheduled sequentially.

```mermaid
flowchart LR
    P1["Phase 1: Architecture & Setup (DONE)"] --> P2["Phase 2: Database, Auth, RBAC & Shell (DONE)"]
    P2 --> P3["Phase 3: Threat Scanner (DONE)"]
    P3 --> P4["Phase 4: Incident Reporting & Extraction (DONE)"]
    P4 --> P5["Phase 5: Evidence Vault & Custody (DONE)"]
    P5 --> P6["Phase 6: ThreatGraph"]
    P6 --> P7["Phase 7: Campaign Detection"]
    P7 --> P8["Phase 8: Risk Engine"]
    P8 --> P9["Phase 9: External Intel Integrations"]
    P9 --> P10["Phase 10: Response Desk"]
    P10 --> P11["Phase 11: Security Hardening & Research"]
    P11 --> P12["Phase 12: Competition & Release Prep"]
```

---

## 2. Phase Breakdown

### Phase 1: Repository, Architecture, Design System & Setup (COMPLETE)
- Workspace baseline inspection and design audit.
- Authoritative `DESIGN.md` in root (deep maritime navy palette, typography, anti-slop rules).
- Scaffolding of decoupled frontend (Next.js 15) and backend (FastAPI, Python 3.12).
- Git repository initialization and baseline verification.

---

### Phase 2: Database, Authentication, RBAC, Dashboard Shell & Navigation (COMPLETE)
- **Database:** PostgreSQL connectivity via async SQLAlchemy 2.0, Alembic migrations, typed models.
- **Models:** Users, Organizations, Memberships, Sessions, and Audit Logs.
- **Authentication:** Argon2id password hashing, cryptographically random session tokens (stored hashed, transferred via HttpOnly SameSite=Lax cookie), session rotation, rate limiting, and CSRF protection.
- **RBAC:** Centralized role enforcement (`Citizen`, `Analyst`, `Administrator`). Citizen is the immutable default on registration; administrative promotion is controlled.
- **Frontend Application Shell:** Tactile maritime navy layout, responsive sidebar/header navigation with authenticated user state.
- **Views:** Login, Register, Protected Dashboard Shell, Profile & Settings foundations, Privacy policy disclosure.

---

### Phase 3: Threat Scanner (COMPLETE & OPERATIONAL)
- **Zero-Network Static URL Analysis:** 18 heuristic rules evaluating scheme safety, IP literals, punycode/homographs, brand impersonation, subdomain depth, high-abuse TLDs, and obfuscation.
- **Message Intelligence:** Cognitive coercion, artificial urgency, credential/OTP harvesting, utility/KYC disconnection threats, law enforcement impersonation ("digital arrest"), task fraud, and foreign sender anomalies.
- **Indicator Extraction & Defanging:** ReDoS-safe extraction and defanging of URLs, domains, IPv4, IPv6, email addresses, and phone numbers.
- **Explainable Scoring Engine:** 0–100 deterministic scoring with per-category ceilings, risk level mapping, categorical verdicts, confidence scoring, and tailored defense recommendations.
- **Database Models & Alembic Migration (`2a4b6c8d0e1f`):** Tables `scans`, `scan_findings`, and `scan_indicators`.
- **FastAPI Endpoints (`/api/v1/scanner/*`):** Endpoints for URL scan, message scan, combined scan, paginated user scan history, detail retrieval, and deletion with ownership verification and CSRF protection.
- **Frontend Scanner Experience (`/scanner`):** Next.js 15 UI with URL, Message, and Combined analysis tabs, pre-fill sample buttons, visual score gauge, findings breakdown, defanged indicators table with copy-to-clipboard buttons, and safe rendering (zero clickable `<a>` links).
- Multi-IOC scanner workspace (SHA-256/SHA-3 hashes, domains, URLs, IPv4/IPv6).
- Explainable classification scores and heuristic attribution breakdown.

---

### Phase 4: Incident Reporting, Structured Fraud Intake & Analyst Triage (COMPLETE & OPERATIONAL)
- **Structured Fraud Reporting Form (`/reports`):** 4-step progressive disclosure intake desk with supportive, victim-neutral language, active threat indicator, financial loss assessment, and privacy pledge.
- **Data Minimization & Sanitization:** Automated scrubbing of payment card PANs (`[REDACTED-CARD-*XXXX]`) and Indian Aadhaar identifiers (`[REDACTED-AADHAAR-*XXXX]`), zero storage of PINs/CVVs/passwords.
- **Static Indicator Extraction & Defanging:** Extraction of URLs, domains, IPv4, IPv6, email addresses, and phone numbers with provenance tracking (`source_field`, `context_snippet`, `confidence`) and zero outbound network probing.
- **Reference ID & Deterministic Synopsis:** Collision-checked human-friendly IDs (`VYUH-YYYY-XXXXXX`) and deterministic incident summaries without black-box LLM dependencies.
- **Status Lifecycle Workflow & State Machine:** Strictly enforced transitions (`SUBMITTED -> TRIAGE -> UNDER_REVIEW -> NEEDS_INFORMATION -> ESCALATED -> RESOLVED -> CLOSED`) with audit trail logging.
- **Analyst Triage Queue (`/analyst/reports`):** Operational triage table with status, priority, category, active threat, and indicator count filters plus search.
- **Analyst Investigation Workstation (`/analyst/reports/[id]`):** Dossier view, defanged observables, duplicate candidate detection, lifecycle transition governance, priority overrides, assignment claims, and private internal notes.
- **Database Models & Alembic Migration (`3c5d7e9f1a2b`):** Tables `incident_reports`, `incident_report_indicators`, `incident_report_timeline`, `incident_report_notes`, and `incident_report_assignments`.

---

### Phase 5: Evidence Vault & Forensic Chain of Custody (COMPLETE & OPERATIONAL)
- **Forensic Ingestion Pipeline:** Whitelist validation (`.png`, `.jpg`, `.jpeg`, `.webp`, `.pdf`, `.txt`, `.csv`, `.eml`), magic byte signature verification, SVG prohibition (Stored XSS mitigation), active malware executable rejection (PE, ELF, Mach-O).
- **AES-256-GCM Storage at Rest:** Private partitioned filesystem storage under authenticated AES-256-GCM encryption with 12-byte random nonces and atomic `.tmp` writes with `0o600` POSIX permissions.
- **Cryptographic Chain of Custody:** Hash-linked append-only ledger (`evidence_custody_events`) linking event $N$ to the canonical SHA-256 digest of event $N-1$ with unbroken sequential verification engine.
- **Integrity Verification Engine:** Live byte-level SHA-256 verification against encrypted disk artifacts, detecting tamper events, disk corruption, or missing artifacts.
- **Citizen Evidence Experience:** Integrated evidence dropzone on report detail views (`/reports/[id]`), allowed formats banner, safe in-browser previews, secure downloads, and GDPR/DPDP-aligned deletion requests.
- **Analyst Investigation Station:** Evidence workspace on analyst reports (`/analyst/reports/[id]`), integrity verification triggers, custody ledger modal with sequential milestones, metadata editing with mandatory audit rationale, and flagging controls.
- **Global Analyst Evidence Inventory (`/analyst/evidence`):** Centralized forensic dashboard with telemetry metric cards, multi-faceted filtering, and forensic wipe capabilities.
- **Database Models & Alembic Migration (`4d6e8f0a2b3c`):** Tables `evidence_items` and `evidence_custody_events`.

---

### Phase 6: ThreatGraph (COMPLETE)
- **Analyst ThreatGraph Canvas Workstation (`/analyst/threatgraph`):** Interactive SVG force-directed canvas with maritime dark navy aesthetic, pan/zoom, node dragging, entity iconography, directional markers, and degree halos.
- **Explainable Link Analysis:** Bounded 1-hop to 3-hop neighborhood expansion, shortest path discovery with human-readable narratives, and common neighbor identification.
- **Entity Resolution & Transactional Merges:** Deterministic normalization across 12 entity types, automated defanging, sensitive data exclusion, and atomic entity merges with rollback snapshots.
- **Relational Adjacency Graph Engine & Migration (`5e7f9a1b3c5d`):** Database models `graph_entities`, `entity_observations`, `graph_relationships`, and `entity_merge_history`.
- **Continuous Synchronization & Backfill:** Event-driven ingestion hooks for incident reports, scans, and evidence files, plus idempotent `reconcile_all` engine.

---

### Phase 7: Campaign Detection (COMPLETE)
- **Analyst Campaign Workstation (`/analyst/campaigns`):** Dedicated threat clustering interface featuring operational telemetry chips, multi-filter candidate queue, detailed dossier inspector, and interactive SVG cluster mini-graph.
- **Deterministic Candidate Detection Engine:** Versioned (`v1.0.0`) rule-based clustering connecting incident reports sharing validated Tier 1 infrastructure (UPI IDs, suspicious domains, phone numbers, crypto wallets).
- **False-Positive Resistance & Generic Infrastructure Policy:** Automated detection and disqualification of public email providers (`gmail.com`), URL shorteners (`bit.ly`), and cloud/CDN resolver IPs.
- **Structured Candidate Explanations:** Real-time generation of plain-English explanations citing actual incident report IDs, observation provenance, and mandatory investigative limitation disclosures.
- **Analyst Lifecycle Review & Split/Merge Workflows:** Validated state transitions (`candidate`, `under_review`, `confirmed`, `rejected`, `monitoring`, `archived`), transactional cluster splits, and merges with mandatory rationale and immutable audit logging.
- **Relational Data Model & Alembic Migration (`6f8a0b2c4d6e`):** Tables `campaigns`, `campaign_incident_memberships`, `campaign_entity_memberships`, `campaign_candidate_explanations`, and `campaign_detection_runs`.

---

### Phase 8: Risk Engine & Composite Scoring (COMPLETE)
- Multi-dimensional deterministic scoring (Threat Severity, Impact, Exposure, Corroboration) with distinct Confidence & Urgency.
- Risk Intelligence Workstation (`/analyst/risk`), embedded Risk Dossiers, calculation traces, history, and auditable analyst overrides.

---

### Phase 9: External Intelligence Integrations (COMPLETE)
- Opt-in, privacy-validated enrichment adapters for URLhaus, ThreatFox, and AbuseIPDB.
- Analyst Intelligence Enrichment Desk (`/analyst/intelligence`) and Provider Settings (`/settings/intelligence`).

---

### Phase 10: Response Desk (COMPLETE)
- Human-in-the-loop response cases, versioned playbooks, task dependencies, non-self-approvals, manual action verification, and verified victim guidance (`/analyst/response`).

---

### Phase 11: Security Hardening & Research Evaluation (COMPLETE)
- Source-level STRIDE threat modeling, 7 confirmed findings fixed with regression tests (CSRF on Phases 6–10, org BOLA isolation, containment & approval replay guards, path traversal, secret key guard, DataMinimizer redaction), and reproducible M4 research evaluation.

---

### Phase 12: Competition Demonstration, Documentation & Release (COMPLETE)
- Idempotent synthetic demo environment (`demo/seed_demo.py` with `--reset-demo` isolation) and `docs/release/DEMO-DATA-GUIDE.md`.
- Competition presentation (`presentation/VYUH-Final-Presentation.pptx`), abstract, one-page summary, technical architecture, 32-item judging Q&A, and demo video production package (`presentation/video/`).
- Final release, installation, local deployment, QA, and known-limitations documentation (`docs/release/`).
