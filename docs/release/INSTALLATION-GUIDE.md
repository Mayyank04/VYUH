# VYUH — Installation Guide

## Prerequisites
- **OS:** macOS (tested on Apple Silicon M4, 16 GB RAM) or Linux
- **Python:** 3.12+
- **Node.js:** 20+ and `npm`

## 1. Clone & Backend Setup
```bash
cd backend
python3.12 -m venv .venv
./.venv/bin/pip install --upgrade pip
./.venv/bin/pip install -e ".[dev]"
```
*(If `pyproject.toml` uses `requirements.txt`, run `./.venv/bin/pip install -r requirements.txt`.)*

## 2. Database Migration & Demo Seed
```bash
cd backend
./.venv/bin/alembic upgrade head
cd ..
backend/.venv/bin/python demo/seed_demo.py
```

## 3. Frontend Setup
```bash
cd frontend
npm install
npm run build
```
