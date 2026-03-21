import asyncio
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Response
from sqlalchemy import text

from backend.database import async_session_factory, engine
from backend.logging import setup_logging
from backend.routers import (
    backoffice_configs,
    charger_configs,
    connections,
    faults,
    messages,
    presets,
    sessions,
)
from backend.simulator.engine import SimulatorEngine

logger = structlog.stdlib.get_logger()

RETENTION_DAYS = 7
RETENTION_CHECK_INTERVAL = 86400  # 24 hours


async def _retention_cleanup_loop():
    while True:
        await asyncio.sleep(RETENTION_CHECK_INTERVAL)
        try:
            async with async_session_factory() as session:
                await session.execute(
                    text(f"DELETE FROM message_logs WHERE timestamp < NOW() - INTERVAL '{RETENTION_DAYS} days'")
                )
                await session.execute(
                    text(f"DELETE FROM sessions WHERE created_at < NOW() - INTERVAL '{RETENTION_DAYS} days'")
                )
                await session.commit()
            await logger.ainfo("retention_cleanup_done", retention_days=RETENTION_DAYS)
        except Exception:
            await logger.aexception("retention_cleanup_failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    await logger.ainfo("vcps_starting")
    sim_engine = SimulatorEngine()
    app.state.engine = sim_engine
    retention_task = asyncio.create_task(_retention_cleanup_loop())
    yield
    await sim_engine.shutdown_all()
    retention_task.cancel()
    try:
        await retention_task
    except asyncio.CancelledError:
        pass
    await engine.dispose()
    await logger.ainfo("vcps_stopped")


app = FastAPI(title="Virtual Chargepoint Simulator", version="0.1.0", lifespan=lifespan)
app.include_router(presets.router)
app.include_router(charger_configs.router)
app.include_router(backoffice_configs.router)
app.include_router(connections.router)
app.include_router(sessions.router)
app.include_router(messages.router)
app.include_router(faults.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/health/db")
async def health_db(response: Response):
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception:
        await logger.aexception("health_db_check_failed")
        response.status_code = 503
        return {"status": "error", "detail": "Database connection failed"}
