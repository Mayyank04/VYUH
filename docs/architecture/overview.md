# VYUH Architecture Overview

**VYUH** (Unified Digital Threat Intelligence & Protection Platform) is structured as a decoupled **Next.js 15 frontend** (`frontend/`) and **FastAPI modular monolith backend** (`backend/`) backed by PostgreSQL (production) or SQLite (local dev/tests) and AES-256-GCM encrypted evidence storage.

## Core Design Principles
- **Local-First & Privacy-Conscious:** Threat scanning runs deterministically in-memory with zero outbound network requests. External intelligence integrations are disabled by default and opt-in only.
- **Modular Boundaries:** HTTP routing (`api/router.py`), security middleware (`core/middleware.py`), domain exceptions (`core/exceptions.py`), service business logic (`services/`), and storage adapters (`infrastructure/storage/`) are cleanly separated.
- **Human-in-the-Loop:** Risk scores, ThreatGraph links, campaign candidates, and Response Desk actions are explainable and require human analyst review.
