import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.db.models import MessageLog
from backend.dependencies import get_engine
from backend.simulator.engine import SimulatorEngine

router = APIRouter(tags=["messages"])


class SendMessageRequest(BaseModel):
    action: str
    payload: dict = {}


@router.get("/connections/{connection_id}/messages")
async def get_messages(
    connection_id: uuid.UUID,
    limit: int = Query(50, le=200),
    action: str | None = None,
    direction: str | None = None,
    engine: SimulatorEngine = Depends(get_engine),
    db: AsyncSession = Depends(get_db),
):
    # Try in-memory buffer first (fast)
    station = engine.get_station(str(connection_id))
    if station and hasattr(station, "_message_log") and station._message_log:
        return station._message_log.get_recent(limit=limit, action=action, direction=direction)

    # Fall back to DB
    stmt = select(MessageLog).where(MessageLog.connection_id == connection_id)
    if action:
        stmt = stmt.where(MessageLog.action == action)
    if direction:
        stmt = stmt.where(MessageLog.direction == direction)
    stmt = stmt.order_by(MessageLog.timestamp.desc()).limit(limit)

    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "direction": r.direction,
            "action": r.action,
            "message_id": r.message_id,
            "payload": r.payload,
            "raw": r.raw,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            "session_id": str(r.session_id) if r.session_id else None,
        }
        for r in rows
    ]


@router.post("/connections/{connection_id}/messages/send")
async def send_message(
    connection_id: uuid.UUID,
    data: SendMessageRequest,
    engine: SimulatorEngine = Depends(get_engine),
):
    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=409, detail="Connection not active")

    result = await station.send_raw(data.action, data.payload)
    return {"status": "sent", "response": result}
