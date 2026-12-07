# Testing Guide

## Backend (`backend/`)
```bash
cd backend
./.venv/bin/ruff check .
./.venv/bin/pytest tests/ -v
./.venv/bin/alembic current
```

## Frontend (`frontend/`)
```bash
cd frontend
npm run lint
npm run typecheck
npm test -- --run --reporter=dot
npm run build
```
