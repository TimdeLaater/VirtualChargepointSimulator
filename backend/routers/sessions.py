import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.db.models import Connection
from backend.db.models import Session as SessionModel
from backend.dependencies import get_engine
from backend.schemas.session import SessionResponse, SessionStartRequest, SessionStopRequest
from backend.simulator.engine import SimulatorEngine

router = APIRouter(tags=["sessions"])


@router.post("/connections/{connection_id}/sessions/start")
async def start_session(
    connection_id: uuid.UUID,
    data: SessionStartRequest,
    db: AsyncSession = Depends(get_db),
    engine: SimulatorEngine = Depends(get_engine),
):
    conn = await db.get(Connection, connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=409, detail="Connection not active")

    result = await station.start_session(
        evse_id=data.evse_id,
        id_token=data.id_token,
        id_token_type=data.id_token_type,
        starting_soc=data.starting_soc,
    )

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    # Persist session to DB
    session_record = SessionModel(
        connection_id=connection_id,
        station_id=conn.station_id,
        evse_id=data.evse_id,
        connector_id=1,
        id_token=data.id_token,
        id_token_type=data.id_token_type,
        transaction_id=result["transaction_id"],
        status="active",
    )
    db.add(session_record)
    await db.commit()
    await db.refresh(session_record)

    return {"status": "started", "transaction_id": result["transaction_id"], "session_id": str(session_record.id)}


@router.post("/connections/{connection_id}/sessions/stop")
async def stop_session(
    connection_id: uuid.UUID,
    data: SessionStopRequest,
    db: AsyncSession = Depends(get_db),
    engine: SimulatorEngine = Depends(get_engine),
):
    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=409, detail="Connection not active")

    result = await station.stop_session(evse_id=data.evse_id, reason=data.stop_reason)

    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])

    # Update session in DB
    stmt = select(SessionModel).where(
        SessionModel.connection_id == connection_id,
        SessionModel.transaction_id == result["transaction_id"],
    )
    db_result = await db.execute(stmt)
    session_record = db_result.scalars().first()
    if session_record:
        session_record.status = "ended"
        session_record.stop_reason = data.stop_reason
        session_record.ended_at = datetime.now(timezone.utc)
        session_record.energy_kwh = result.get("energy_kwh", 0)
        await db.commit()

    return {"status": "ended", "transaction_id": result["transaction_id"], "energy_kwh": result.get("energy_kwh", 0)}


@router.get("/connections/{connection_id}/sessions", response_model=list[SessionResponse])
async def list_sessions(connection_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SessionModel)
        .where(SessionModel.connection_id == connection_id)
        .order_by(SessionModel.created_at.desc())
    )
    return result.scalars().all()


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    session = await db.get(SessionModel, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session
