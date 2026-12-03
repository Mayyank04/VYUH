# VYUH — Local Deployment Guide (₹0 Local-First)

## 1. Start the Backend API (Port 8000)
```bash
cd backend
./.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Verify health:
```bash
curl -s http://127.0.0.1:8000/health
```

## 2. Start the Frontend Workstation (Port 3000)
For development:
```bash
cd frontend
npm run dev
```
Or for production-built local serving:
```bash
cd frontend
npm run build && npm run start
```
Open `http://localhost:3000` in your browser.

## 3. Environment Notes
- **Database:** Defaults to local SQLite (`backend/vyuh_dev.db`). Set `DATABASE_URL` in `backend/.env` to use PostgreSQL.
- **Secret Key:** For non-dev environments, set a strong `SECRET_KEY` and `EVIDENCE_MASTER_KEY` in `backend/.env` (Phase 11 enforces secret-key startup guards outside dev/test).
- **Resetting Demo Data:** Run `backend/.venv/bin/python demo/seed_demo.py --reset-demo` to remove only synthetic demo records.
