# VYUH — Unified Digital Threat Intelligence & Protection Platform

> **"See the threat. Connect the evidence. Protect the next victim."**

[![Status: Phase 1 Operational](https://img.shields.io/badge/Status-Phase%201%20Operational-0ea5e9?style=flat-square)](./docs/design/UI-ROADMAP.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981?style=flat-square)](./LICENSE)
[![Design Standard: Global Human-Quality](https://img.shields.io/badge/Design%20Standard-Antigravity%20Global-8b5cf6?style=flat-square)](./DESIGN.md)

---

## 1. Executive Overview

VYUH is an open-source, local-first cybersecurity command-center and threat intelligence platform designed for security engineers, threat analysts, and digital forensics investigators. It replaces generic AI-generated dashboard patterns with an authentic, high-density, evidence-first investigation environment.

### Core Platform Pillars:
- **Evidence-First Provenance:** Every threat score, correlation, and attribution is cryptographically verifiable (SHA-256 / SHA-3) and logged in an immutable chain of custody.
- **Deep Maritime Command-Center Aesthetic:** Purposefully designed on a `#080c14` maritime navy canvas with strict WCAG 2.1 AA text contrast (> 7:1) and crisp hairline borders (`#1f2d42`). No purple orbs, no glassmorphism, no fake metrics.
- **Explainable Machine Learning:** Threat classifications disclose underlying feature attributions rather than opaque probability scores.
- **Local-First & Zero-Telemetry:** Runs completely on your local workstation or private cloud without unprompted outbound data leakage.

---

## 2. Architecture & Tech Stack

```
/Users/mayankgautam/Desktop/cyber/
├── DESIGN.md                  # Comprehensive Design System Specification
├── docs/
│   ├── architecture/
│   │   └── ARCHITECTURE.md    # System topology, API contracts & security boundaries
│   └── design/
│       ├── VYUH-DESIGN-AUDIT.md # Baseline route inventory & audit scorecards
│       ├── DESIGN-DECISIONS.md  # Architectural design rationale
│       └── UI-ROADMAP.md        # 12-phase development roadmap
├── frontend/                  # Next.js 15, React 19, TypeScript, Tailwind, Vitest
└── backend/                   # Python 3.12, FastAPI, Pydantic, Pytest, Ruff
```

### Technology Matrix:
| Layer | Technologies | Role |
|-------|--------------|------|
| **Frontend** | Next.js 15, React 19, TypeScript, Tailwind CSS, Lucide | High-density tactile command-center interface |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, Uvicorn | High-performance asynchronous REST & telemetry gateway |
| **Persistence** | PostgreSQL 16 (Relational & JSONB), SQLite (Unit Tests) | Structured threat indicators & audit logging |
| **Verification** | Vitest, Pytest, Ruff, TypeScript (`tsc --noEmit`) | Deterministic quality assurance & CI checks |
| **Orchestration**| Docker & Docker Compose | Containerized local multi-service development |

---

## 3. Local Development Quickstart

### Prerequisites:
- **Node.js:** v20+ (Verified on v24.15.0)
- **Python:** 3.12+ (Verified on 3.12.4)
- **Docker:** (Optional for containerized PostgreSQL)

### 3.1 Backend Setup & Execution
```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run linting and unit tests
ruff check .
pytest

# Start development server on port 8000
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- API Health Check: `http://localhost:8000/api/v1/health`
- Telemetry Overview: `http://localhost:8000/api/v1/telemetry`
- System Info: `http://localhost:8000/api/v1/system/info`

### 3.2 Frontend Setup & Execution
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Run typecheck and tests
npm run typecheck
npm run test

# Start Next.js development server on port 3000
npm run dev
```
- Open `http://localhost:3000` to inspect the Phase 1 Command Center.

---

## 4. Phase 1 Implementation Status

- [x] Workspace inspected and baseline documented.
- [x] Global design skills verified (`humanizer`, `taste-skill`, `awesome-design-md`, `ponytail`, `impeccable`).
- [x] Global Antigravity instructions backed up and updated (`~/.gemini/AGENTS.md`).
- [x] Isolated Git repository initialized (`/Users/mayankgautam/Desktop/cyber`).
- [x] Authoritative design system established in root (`DESIGN.md`).
- [x] Design audit, architectural decisions, and UI roadmap authored (`docs/design/`).
- [x] FastAPI backend scaffolded with health, telemetry, and strict security headers.
- [x] Next.js 15 frontend scaffolded with semantic Tailwind tokens and tactile command center.
- [x] Vitest and Pytest test suites written and passing.

---

## 5. License & Attribution

VYUH is distributed under the MIT License. Design system patterns are informed by analytical research of production systems cataloged in `awesome-design-md` (including Linear, ClickHouse, and Supabase).
