import time
import uuid

import websockets
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.db.models import BackofficeConfig
from backend.schemas.backoffice_config import (
    BackofficeConfigCreate,
    BackofficeConfigResponse,
    BackofficeConfigUpdate,
)

router = APIRouter(prefix="/backoffice-configs", tags=["backoffice-configs"])


@router.post("", response_model=BackofficeConfigResponse, status_code=201)
async def create_backoffice_config(
    data: BackofficeConfigCreate, db: AsyncSession = Depends(get_db)
):
    config = BackofficeConfig(**data.model_dump())
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return config


@router.get("", response_model=list[BackofficeConfigResponse])
async def list_backoffice_configs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(BackofficeConfig).order_by(BackofficeConfig.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{config_id}", response_model=BackofficeConfigResponse)
async def get_backoffice_config(config_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    config = await db.get(BackofficeConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Backoffice config not found")
    return config


@router.put("/{config_id}", response_model=BackofficeConfigResponse)
async def update_backoffice_config(
    config_id: uuid.UUID, data: BackofficeConfigUpdate, db: AsyncSession = Depends(get_db)
):
    config = await db.get(BackofficeConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Backoffice config not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(config, field, value)
    await db.commit()
    await db.refresh(config)
    return config


@router.delete("/{config_id}", status_code=204)
async def delete_backoffice_config(config_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    config = await db.get(BackofficeConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Backoffice config not found")
    await db.delete(config)
    await db.commit()


@router.post("/{config_id}/test")
async def test_backoffice_config(
    config_id: uuid.UUID, response: Response, db: AsyncSession = Depends(get_db)
):
    config = await db.get(BackofficeConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Backoffice config not found")
    try:
        start = time.monotonic()
        url = f"{config.ws_url}/VCPS-TEST"
        ws = await websockets.connect(
            url,
            subprotocols=["ocpp2.0.1", "ocpp1.6"],
            open_timeout=5,
        )
        latency_ms = round((time.monotonic() - start) * 1000)
        await ws.close()
        return {"status": "ok", "latency_ms": latency_ms}
    except Exception as e:
        response.status_code = 502
        return {"status": "error", "detail": str(e)}
