# G45 frontend

This directory contains the React/TypeScript/Vite frontend for the G45 Healthcare Access backend. It uses the aggregate FastAPI contract documented in [`../docs/API_CONTRACT.md`](../docs/API_CONTRACT.md) and does not contain household-level data, model assignments, credentials, or API keys.

## Local development

From `frontend/`, install dependencies and start Vite:

```bash
pnpm install --frozen-lockfile
pnpm dev
```

The package scripts also provide the verification commands:

```bash
pnpm typecheck
pnpm build
```

The development server uses `http://localhost:5173`, which is one of the backend's default allowed CORS origins. The frontend defaults to `http://127.0.0.1:8000/api`; override it without committing a secret when the API is elsewhere:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000/api pnpm dev
```

In a second terminal, follow [`../docs/BACKEND_SETUP.md`](../docs/BACKEND_SETUP.md) to create the local virtual environment, explicitly run `python -m backend.app.seed` when the approved aggregate research artifacts are available, and run the API on port 8000. API startup initializes SQLite schema and migrations only; it does not seed research data or load the LCA inference artifact. If the approved Phase 2B assignment artifact is not present, the API can still start but aggregate research endpoints remain empty or unavailable; the frontend displays those states rather than substituting demo values.

## Data and security boundaries

The frontend calls only documented aggregate endpoints. It does not call or create a household classification endpoint. Household analysis remains visibly disabled because the backend has no inference route or supported input schema. Report endpoints require `X-API-Key`; the key must remain server-side and is intentionally not accepted through browser code or Vite client variables. A deployed report experience needs a server-side proxy with secret storage, authentication, TLS, and network controls.

Do not broaden backend CORS to arbitrary origins. For a deployed frontend, add its exact HTTPS origin to the backend's deliberate CORS configuration as a separate deployment change, and keep report authentication server-side.
