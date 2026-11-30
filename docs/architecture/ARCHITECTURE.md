# VYUH — System Architecture Specification

**Status:** Phase 1 Foundation Approved  
**Platform:** VYUH (Unified Digital Threat Intelligence & Protection Platform)  
**Security Classification:** Local-First / Enterprise SecOps  

---

## 1. System Topology Overview

VYUH is engineered as a decoupled, modular, local-first threat intelligence platform. The architecture emphasizes rapid forensic analysis, cryptographic evidence provenance, and high-density operational telemetry.

```mermaid
graph TD
    subgraph Client["Analyst Workspace (Frontend)"]
        UI["Next.js 15 App Router / React 19"]
        DesignTokens["DESIGN.md CSS Variables & Tailwind"]
        Canvas["Cytoscape.js ThreatGraph Engine"]
        State["Zod / React Query Client Cache"]
    end

    subgraph Gateway["API & Security Boundary"]
        FastAPI["FastAPI 0.115+ (Python 3.12)"]
        SecHeaders["Security Headers Middleware (CSP, HSTS, XFO)"]
        RateLimiter["Rate Limiting & Input Sanitization"]
        AuthMiddleware["Argon2id & Session Governance"]
    end

    subgraph CoreServices["Backend Engines"]
        HealthService["Health & Node Telemetry Service"]
        EvidenceEngine["Cryptographic Integrity Engine (SHA-256/3)"]
        GraphEngine["NetworkX Threat Actor Correlation"]
        IOCClassifier["Scikit-Learn Explainable Classifier"]
    end

    subgraph DataPersistence["Persistence Tier"]
        Postgres["PostgreSQL 16 (JSONB, Relational, Indices)"]
        SQLiteTest["SQLite In-Memory (Isolated Unit Tests)"]
        EvidenceVault["Local Encrypted Evidence Store"]
    end

    UI --> Gateway
    Gateway --> CoreServices
    CoreServices --> DataPersistence
```

---

## 2. Technology Stack Justification

### 2.1 Frontend Tier
- **Framework:** Next.js 15 (React 19, App Router)
  - *Rationale:* Server-side rendering for fast initial load, strict client boundaries for interactive investigation canvases (`'use client'`), zero-configuration bundling.
- **Language:** TypeScript 5.x (Strict mode enabled)
  - *Rationale:* End-to-end type safety for complex forensic payloads (IOC models, CVE metadata, graph node attributes).
- **Styling:** Tailwind CSS 3.4+ configured with `DESIGN.md` semantic tokens.
  - *Rationale:* Rapid tactile component authoring without CSS bloat, exact color token adherence, zero runtime CSS-in-JS overhead.
- **Graph Visualization:** Cytoscape.js (Scheduled for Phase 5)
  - *Rationale:* Deterministic graph algorithms (dagre, cose), WebGL canvas rendering capable of handling 10,000+ threat nodes without DOM churn.
- **Icons:** `lucide-react`
  - *Rationale:* Crisp, accessible, tree-shakeable SVG icons used strictly for orientation, navigation, and severity markers (never decoratively).

### 2.2 Backend Tier
- **Framework:** FastAPI (Python 3.12+)
  - *Rationale:* Asynchronous ASGI performance, automatic OpenAPI schema generation, strict Pydantic v2 data validation, native integration with Python scientific and forensic libraries.
- **Data Validation & Settings:** Pydantic v2
  - *Rationale:* High-performance Rust-backed data parsing, strict RFC compliant validation for IP addresses, URLs, and cryptographic hashes.
- **Forensic & Graph Computing:** NetworkX, Scikit-learn, hashlib
  - *Rationale:* Standard forensic graph traversal, actor clustering, and deterministic SHA-256/SHA-3 calculation.

### 2.3 Persistence Tier
- **Primary Database:** PostgreSQL 16
  - *Rationale:* Native JSONB support for unstructured threat feeds, ACID compliance for evidence audit logs, robust indexing for high-speed IOC search.
- **Test Database:** SQLite (In-memory)
  - *Rationale:* Instantaneous unit testing without external service dependencies.

---

## 3. Directory Layout & Conventions

```
/Users/mayankgautam/Desktop/cyber/
├── .git/                      # Isolated Git repository
├── .gitignore                 # Universal ignores
├── .env.example               # Root environment template
├── docker-compose.yml         # Containerized local orchestration
├── README.md                  # Project overview and runbooks
├── DESIGN.md                  # Authoritative Design System Specification
├── docs/
│   ├── architecture/
│   │   └── ARCHITECTURE.md    # System Architecture (this document)
│   └── design/
│       ├── VYUH-DESIGN-AUDIT.md # Baseline route audit & scorecards
│       ├── DESIGN-DECISIONS.md  # Architectural design rationale
│       └── UI-ROADMAP.md        # 12-phase execution roadmap
├── frontend/
│   ├── Dockerfile
│   ├── package.json           # Next.js 15, React 19, TypeScript, Tailwind
│   ├── tsconfig.json          # Strict TypeScript config
│   ├── tailwind.config.ts     # Semantic color token mapping
│   ├── postcss.config.mjs
│   ├── next.config.ts
│   ├── vitest.config.ts       # Vitest test harness
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx     # Root command center shell
│   │   │   ├── page.tsx       # Phase 1 operational overview
│   │   │   └── globals.css    # VYUH design tokens & utilities
│   │   └── components/        # Reusable tactile components
│   └── tests/                 # Frontend component & integration tests
└── backend/
    ├── Dockerfile
    ├── requirements.txt       # FastAPI, Pydantic, Pytest, Ruff
    ├── pyproject.toml         # Ruff linter & Pytest configurations
    ├── app/
    │   ├── __init__.py
    │   ├── main.py            # FastAPI entrypoint, middleware, routers
    │   └── core/
    │       ├── __init__.py
    │       └── config.py      # Pydantic Settings
    └── tests/
        ├── __init__.py
        └── test_health.py     # Verification test suite
```

---

## 4. Security & Governance Boundaries

1. **Defense in Depth Middleware:**
   - Strict CORS origin filtering (explicit whitelist; wildcard `*` forbidden).
   - Security headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, strict `Content-Security-Policy`.
2. **Cryptographic Integrity:**
   - All uploaded evidence artifacts are hashed immediately upon receipt with SHA-256 and SHA-3-256.
   - Hash values are immutable and logged with timestamp and user ID in the evidence chain-of-custody ledger.
3. **Local-First & Data Sovereignty:**
   - No telemetry or user data is dispatched to third-party tracking services or external LLM APIs without explicit user consent and configuration.

---

## 5. Phase 1 API Contract

### Health Endpoint
- **Path:** `GET /api/v1/health`
- **Response Format:**
  ```json
  {
    "status": "healthy",
    "service": "vyuh-threat-backend",
    "version": "1.0.0",
    "environment": "development",
    "timestamp": "2026-11-30T18:30:00Z"
  }
  ```

### Telemetry Endpoint
- **Path:** `GET /api/v1/telemetry`
- **Response Format:**
  ```json
  {
    "status": "operational",
    "system": {
      "platform": "macOS",
      "architecture": "arm64",
      "python_version": "3.12.4"
    },
    "subsystems": {
      "database": "ready",
      "evidence_engine": "ready",
      "graph_engine": "initialized"
    }
  }
  ```
