# VCPS — Virtual Chargepoint Simulator

OCPP 2.0.1 virtual charger simulator for testing the Infuse CPMS.

## Quick start

```bash
# Start Postgres
docker compose up postgres -d

# Install dependencies
uv sync
cd frontend && npm install && cd ..

# Run both backend + frontend
uv run vcps-dev
```

- **Backend (FastAPI):** http://localhost:8000
- **Frontend (Vue):** http://localhost:5173
- **API docs:** http://localhost:8000/docs

## Run individually

```bash
uv run vcps-backend     # FastAPI on :8000
cd frontend && npm run dev   # Vue on :5173
```

## Project structure

```
VirtualChargepointSimulator/
├── backend/
│   ├── app.py              # FastAPI app + lifespan
│   ├── config.py           # Pydantic Settings (env vars)
│   ├── database.py         # async SQLAlchemy engine
│   ├── dependencies.py     # FastAPI dependency injection
│   ├── logging.py          # structlog setup
│   ├── db/                 # SQLAlchemy models + Alembic migrations
│   ├── routers/            # FastAPI route handlers
│   ├── schemas/            # Pydantic request/response schemas
│   ├── simulator/          # OCPP simulator engine
│   └── presets/            # Charger manufacturer presets
├── frontend/               # Vue 3 + TypeScript + Vite + Tailwind CSS
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── tests/
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml
```

## Tech stack

- **Python 3.13** / uv
- **FastAPI** + uvicorn — REST control plane
- **Vue 3** + TypeScript + Vite + Tailwind CSS — frontend
- **OCPP** — `mobilityhouse/ocpp` library (2.0.1)
- **PostgreSQL** + SQLAlchemy 2 async + Alembic
- **structlog** — structured JSON logging
