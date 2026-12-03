# VYUH — Pre-Recording Checklist

## 1. Environment & Database Prep
- [ ] Run `backend/.venv/bin/alembic upgrade head` inside `backend/`.
- [ ] Run `backend/.venv/bin/python demo/seed_demo.py --reset-demo && backend/.venv/bin/python demo/seed_demo.py`.
- [ ] Start backend (`cd backend && ./.venv/bin/uvicorn app.main:app --port 8000`) and verify `/health` returns 200.
- [ ] Start frontend (`cd frontend && npm run dev` or `npm run start` after `npm run build`) and verify `http://localhost:3000`.

## 2. Browser & Screen Prep
- [ ] Set browser viewport to `1440×900` (100% zoom) and hide bookmarks bar & extensions.
- [ ] Close unrelated notifications (macOS Do Not Disturb ON).
- [ ] Pre-test logins for `citizen.demo@vyuh.example`, `analyst.demo@vyuh.example`, and `lead.demo@vyuh.example` (password: `DemoUser123!`).

## 3. Recording & Post-Check
- [ ] Verify audio input level before recording full take.
- [ ] Confirm no real personal data, local paths, or secrets appear on screen.
- [ ] Verify final video duration is 4:45–5:15 and text is legible at 1080p.
