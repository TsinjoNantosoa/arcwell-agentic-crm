# Arcwell Agentic CRM

Arcwell demonstrates how to add governed AI to an existing CRM: tenant-scoped context, retrieval with access filters, structured recommendations, human approval before mutations, audit trails, background automation and operational telemetry.

## Quick start

1. Start Docker Desktop.
2. Copy `backend/.env.example` to `backend/.env` and replace secrets for non-demo use.
3. Run `docker compose up --build`.
4. Run `docker compose exec backend python -m scripts.seed_demo`.
5. Open `http://localhost:5173` and sign in with `manager@arcwell.demo` / `demo123`.

API docs are at `http://localhost:8000/docs`; Prometheus metrics are at `/metrics`.

## Local validation

```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\pytest
.venv\Scripts\ruff check app tests scripts
cd ..\front
npm ci
npm run build
```

See [backend/docs/architecture.md](backend/docs/architecture.md), [backend/docs/security.md](backend/docs/security.md), and [backend/docs/runbook.md](backend/docs/runbook.md).
