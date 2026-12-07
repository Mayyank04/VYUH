# Backend Architecture (`backend/`)

- **Framework:** Python 3.12, FastAPI, async SQLAlchemy 2.0, Pydantic v2, Alembic.
- **Structure:**
  - `app/main.py`: FastAPI initialization, middleware stack (`RequestIDMiddleware`, `SecurityHeadersMiddleware`, `CORSMiddleware`), global exception handlers, `/api/v1/health`, `/api/v1/telemetry`, `/api/v1/system/info`.
  - `app/core/`: Settings & production validators (`config.py`), domain exceptions (`exceptions.py`), HTTP middleware (`middleware.py`).
  - `app/api/router.py`: Centralized registration of all `/api/v1/*` domain routers.
  - `app/services/`: Domain services (auth, scanner, incidents, evidence, threatgraph, campaigns, risk, intelligence, response).
  - `app/infrastructure/storage/`: Durable S3-compatible and local AES-256-GCM storage adapters.
  - `app/models/` & `app/schemas/`: SQLAlchemy ORM models and Pydantic request/response contracts.
