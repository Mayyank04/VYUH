# Database Architecture

- **ORM & Migrations:** Async SQLAlchemy 2.0 + Alembic (`backend/alembic/`, current head `9c1d3e5f7a9b`).
- **Environments:**
  - **Development / Tests:** SQLite (`sqlite+aiosqlite:///vyuh_dev.db`) or local PostgreSQL.
  - **Production:** Managed PostgreSQL (`postgresql+asyncpg://...`) enforced at startup (`validate_production_config` rejects `sqlite` when `ENVIRONMENT=production`).
- **Transaction Boundaries:** `get_db()` in `app/api/deps.py` yields an isolated `AsyncSession` per request, committing on success and rolling back on exception.
