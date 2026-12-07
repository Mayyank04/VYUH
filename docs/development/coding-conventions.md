# Coding Conventions

## Frontend (`frontend/src/`)
- **Components:** `PascalCase.tsx` (`IncidentDetails.tsx`)
- **Hooks:** `useSomething.ts`
- **API Modules:** `*Api.ts` / `feature.api.ts`
- **Tests:** `*.test.ts` / `*.test.tsx`
- **Separation:** Keep business rules on the backend; use `@/lib/api` (`ApiError`) for HTTP transport.

## Backend (`backend/app/`)
- **Files & Functions:** `snake_case.py`
- **Classes & Exceptions:** `PascalCase` (`*Error` suffix for domain exceptions per Ruff `N818`)
- **Constants:** `UPPER_SNAKE_CASE`
- **Tests:** `test_*.py`
