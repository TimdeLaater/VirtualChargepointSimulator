import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class SessionStartRequest(BaseModel):
    evse_id: int
    id_token: str
    id_token_type: str = "Central"
    starting_soc: float = 0


class SessionStopRequest(BaseModel):
    evse_id: int
    stop_reason: str = "Local"


class SessionResponse(BaseModel):
    id: uuid.UUID
    connection_id: uuid.UUID
    station_id: str
    evse_id: int
    connector_id: int
    id_token: str
    id_token_type: str
    transaction_id: str
    status: str
    stop_reason: str | None
    started_at: datetime
    ended_at: datetime | None
    energy_kwh: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}
