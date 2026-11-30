# VYUH — Local Development & Setup Runbook

**Environment:** macOS (Apple Silicon M4) / Linux / WSL2  
**Tooling Budget:** ₹0 (Local-First Open-Source Stack)  

---

## 1. System Prerequisites

Ensure the following runtimes are installed on your workstation:
- **Node.js:** v20+ (Verified on v24.15.0) & npm 10+
- **Python:** v3.12+ (Verified on 3.12.4 via Homebrew `/opt/homebrew/bin/python3.12`)
- **Docker & Docker Compose:** (Optional, for containerized PostgreSQL)

---

## 2. Backend Setup & Execution

### 2.1 Virtual Environment & Dependencies
```bash
# Navigate to backend directory
cd backend

# Create dedicated Python 3.12 virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install locked dependencies
pip install -r requirements.txt
```

### 2.2 Database Migrations (Alembic)
```bash
# For local development with SQLite
DATABASE_URL="sqlite+aiosqlite:///vyuh_dev.db" alembic upgrade head

# Or with PostgreSQL (via Docker Compose)
# docker compose up -d db
# alembic upgrade head
```

### 2.3 Running Backend Quality Checks & Tests
```bash
# Run Ruff linting
ruff check .

# Run Pytest suite
pytest
```

### 2.4 Start Development Server
```bash
# Start FastAPI ASGI server on port 8000
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Interactive Swagger API Docs: `http://localhost:8000/docs`
- Health Endpoint: `http://localhost:8000/api/v1/health`
- Telemetry Endpoint: `http://localhost:8000/api/v1/telemetry`

---

## 3. Frontend Setup & Execution

### 3.1 Installation
```bash
# Navigate to frontend directory
cd frontend

# Install npm packages
npm install
```

### 3.2 Running Quality Checks & Tests
```bash
# TypeScript compilation check
npm run typecheck

# Vitest component & interface test suite
npm run test

# Production build validation
npm run build
```

### 3.3 Start Frontend Development Server
```bash
# Launch Next.js 15 dev server on port 3000
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 4. End-to-End Orchestration via Docker Compose

To launch all services (PostgreSQL 16, FastAPI backend, Next.js frontend) in isolated containers:
```bash
# From the project root
docker compose up --build -d

# Check service health
docker compose ps
```
