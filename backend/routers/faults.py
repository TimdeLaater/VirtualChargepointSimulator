import asyncio
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.dependencies import get_engine
from backend.simulator.engine import SimulatorEngine

router = APIRouter(tags=["faults"])


class FaultRequest(BaseModel):
    evse_id: int
    connector_id: int
    reason_code: str = "OtherError"
    duration_seconds: int | None = None  # auto-recover after N seconds


class RecoverRequest(BaseModel):
    evse_id: int
    connector_id: int


@router.post("/connections/{connection_id}/fault")
async def inject_fault(
    connection_id: uuid.UUID,
    data: FaultRequest,
    engine: SimulatorEngine = Depends(get_engine),
):
    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=409, detail="Connection not active")

    await station.inject_fault(data.evse_id, data.connector_id, data.reason_code)

    if data.duration_seconds:
        async def _auto_recover():
            await asyncio.sleep(data.duration_seconds)
            await station.recover_fault(data.evse_id, data.connector_id)

        asyncio.create_task(_auto_recover())

    return {"status": "faulted", "evse_id": data.evse_id, "connector_id": data.connector_id}


@router.post("/connections/{connection_id}/recover")
async def recover_fault(
    connection_id: uuid.UUID,
    data: RecoverRequest,
    engine: SimulatorEngine = Depends(get_engine),
):
    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=409, detail="Connection not active")

    await station.recover_fault(data.evse_id, data.connector_id)
    return {"status": "recovered", "evse_id": data.evse_id, "connector_id": data.connector_id}
