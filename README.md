# VCPS — Virtual Chargepoint Simulator

OCPP 2.0.1 virtual charger simulator for testing the Infuse CPMS.

## Quick start

```bash
# Start Postgres
docker compose up postgres -d

# Install dependencies
uv sync

# Run both backend + frontend
uv run vcps-dev
```

- **Backend (FastAPI):** http://localhost:8000
- **Frontend (Streamlit):** http://localhost:8501
- **API docs:** http://localhost:8000/docs

## Run individually

```bash
uv run vcps-backend     # FastAPI on :8000
uv run vcps-frontend    # Streamlit on :8501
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
├── frontend/
│   └── app.py              # Streamlit UI (talks to backend via httpx)
├── tests/
├── main.py                 # Entry points (backend / frontend / dev)
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml
```

## Tech stack

- **Python 3.13** / uv
- **FastAPI** + uvicorn — REST control plane
- **Streamlit** — dev UI
- **OCPP** — `mobilityhouse/ocpp` library (2.0.1)
- **PostgreSQL** + SQLAlchemy 2 async + Alembic
- **structlog** — structured JSON logging
