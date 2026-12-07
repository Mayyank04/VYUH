# Frontend Architecture (`frontend/`)

- **Framework:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 3.
- **Design System:** Editorial Intelligence palette (`#F3F1EA` warm mineral canvas, `#FAF9F5` elevated surface, `#202923` ink, `#326C70` muted petrol accent) with `Newsreader`, `IBM Plex Sans`, and `IBM Plex Mono` fonts, plus `.dark` mode via `ThemeContext`.
- **Layers:**
  - `src/app/`: Route entrypoints, `layout.tsx`, `error.tsx`, `not-found.tsx`, `terms/`, `privacy/`.
  - `src/components/ui/`: Reusable primitives (`Button`, `Badge`, `PageHeader`, `EmptyState`, `AlertBanner`, `Skeleton`, `Toast`).
  - `src/features/`: Feature barrel modules (`auth`, `scanner`, `incidents`, `evidence`, `threatgraph`, `campaigns`, `risk`, `intelligence`, `response`).
  - `src/lib/`: Centralized API client (`api.ts`), typed `ApiError` (`errors/apiError.ts`), and domain API adapters (`*Api.ts`).
  - `src/context/`: `AuthContext` (server-side HttpOnly session) and `ThemeContext`.
