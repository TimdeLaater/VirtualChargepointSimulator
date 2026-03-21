import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.db.models import ChargerConfig, Connection
from backend.schemas.charger_config import (
    ChargerConfigCreate,
    ChargerConfigResponse,
    ChargerConfigUpdate,
)

router = APIRouter(prefix="/charger-configs", tags=["charger-configs"])


@router.post("", response_model=ChargerConfigResponse, status_code=201)
async def create_charger_config(data: ChargerConfigCreate, db: AsyncSession = Depends(get_db)):
    config = ChargerConfig(**data.model_dump())
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return config


@router.get("", response_model=list[ChargerConfigResponse])
async def list_charger_configs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChargerConfig).order_by(ChargerConfig.created_at.desc()))
    return result.scalars().all()


@router.get("/{config_id}", response_model=ChargerConfigResponse)
async def get_charger_config(config_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    config = await db.get(ChargerConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Charger config not found")
    return config


@router.put("/{config_id}", response_model=ChargerConfigResponse)
async def update_charger_config(
    config_id: uuid.UUID, data: ChargerConfigUpdate, db: AsyncSession = Depends(get_db)
):
    config = await db.get(ChargerConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Charger config not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(config, field, value)
    await db.commit()
    await db.refresh(config)
    return config


@router.delete("/{config_id}", status_code=204)
async def delete_charger_config(config_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    config = await db.get(ChargerConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Charger config not found")
    # Check no active connection references this config
    result = await db.execute(
        select(Connection).where(
            Connection.charger_config_id == config_id,
            Connection.status.in_(["connecting", "connected"]),
        )
    )
    if result.scalars().first():
        raise HTTPException(
            status_code=409, detail="Cannot delete: active connection references this config"
        )
    await db.delete(config)
    await db.commit()
