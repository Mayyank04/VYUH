# Local Development Setup

## Backend (`backend/`)
```bash
cd backend
python3.12 -m venv .venv
./.venv/bin/pip install -r requirements.txt
./.venv/bin/alembic upgrade head
./.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Frontend (`frontend/`)
```bash
cd frontend
npm ci
npm run dev
```

## Synthetic Demo Data
```bash
backend/.venv/bin/python demo/seed_demo.py
```
