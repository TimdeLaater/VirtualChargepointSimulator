import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.db.models import BackofficeConfig, ChargerConfig, Connection
from backend.dependencies import get_engine
from backend.schemas.connection import (
    ConnectionCreate,
    ConnectionResponse,
    ConnectionStatusResponse,
)
from backend.simulator.engine import SimulatorEngine

router = APIRouter(prefix="/connections", tags=["connections"])


@router.post("", response_model=ConnectionResponse, status_code=201)
async def create_connection(
    data: ConnectionCreate,
    db: AsyncSession = Depends(get_db),
    engine: SimulatorEngine = Depends(get_engine),
):
    # Validate references
    charger_config = await db.get(ChargerConfig, data.charger_config_id)
    if not charger_config:
        raise HTTPException(status_code=404, detail="Charger config not found")
    backoffice_config = await db.get(BackofficeConfig, data.backoffice_config_id)
    if not backoffice_config:
        raise HTTPException(status_code=404, detail="Backoffice config not found")

    # Create DB record
    conn = Connection(
        name=data.name,
        station_id=data.station_id,
        charger_config_id=data.charger_config_id,
        backoffice_config_id=data.backoffice_config_id,
        basic_auth_user=data.basic_auth_user,
        basic_auth_password=data.basic_auth_password,
        client_cert_path=data.client_cert_path,
        client_key_path=data.client_key_path,
        status="connecting",
    )
    db.add(conn)
    await db.commit()
    await db.refresh(conn)

    # Start the simulator connection
    try:
        await engine.start_connection(
            connection_id=str(conn.id),
            station_id=data.station_id,
            ocpp_version=charger_config.ocpp_version,
            vendor_name=charger_config.vendor_name,
            model=charger_config.model,
            serial_number=charger_config.serial_number,
            firmware_version=charger_config.firmware_version,
            evse_count=charger_config.evse_count,
            connectors_per_evse=charger_config.connectors_per_evse,
            connector_types=charger_config.connector_types,
            variable_store_data=charger_config.variable_store,
            ws_url=backoffice_config.ws_url,
            security_profile=backoffice_config.security_profile,
            ca_cert_path=backoffice_config.ca_cert_path,
            basic_auth_user=data.basic_auth_user,
            basic_auth_password=data.basic_auth_password,
            client_cert_path=data.client_cert_path,
            client_key_path=data.client_key_path,
        )
        conn.status = "connected"
        conn.connected_at = datetime.now(timezone.utc)
    except Exception as e:
        conn.status = "error"
        conn.error_message = str(e)

    await db.commit()
    await db.refresh(conn)
    return conn


@router.get("", response_model=list[ConnectionResponse])
async def list_connections(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Connection).order_by(Connection.created_at.desc()))
    return result.scalars().all()


@router.get("/{connection_id}", response_model=ConnectionResponse)
async def get_connection(connection_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    conn = await db.get(Connection, connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    return conn


@router.get("/{connection_id}/status", response_model=ConnectionStatusResponse)
async def get_connection_status(
    connection_id: uuid.UUID,
    engine: SimulatorEngine = Depends(get_engine),
):
    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=404, detail="Connection not active")
    summary = station.get_status_summary()
    return ConnectionStatusResponse(id=connection_id, **summary)


@router.post("/{connection_id}/boot")
async def boot_connection(
    connection_id: uuid.UUID,
    engine: SimulatorEngine = Depends(get_engine),
):
    import asyncio

    station = engine.get_station(str(connection_id))
    if not station:
        raise HTTPException(status_code=409, detail="Connection not active")
    asyncio.create_task(station._boot())
    return {"status": "boot_initiated"}


@router.delete("/{connection_id}", status_code=204)
async def delete_connection(
    connection_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    engine: SimulatorEngine = Depends(get_engine),
):
    conn = await db.get(Connection, connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    await engine.stop_connection(str(connection_id))
    await db.delete(conn)
    await db.commit()
