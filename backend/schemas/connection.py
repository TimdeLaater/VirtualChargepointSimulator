import uuid
from datetime import datetime

from pydantic import BaseModel


class ConnectionCreate(BaseModel):
    name: str
    station_id: str
    charger_config_id: uuid.UUID
    backoffice_config_id: uuid.UUID
    basic_auth_user: str | None = None
    basic_auth_password: str | None = None
    client_cert_path: str | None = None
    client_key_path: str | None = None


class ConnectionResponse(BaseModel):
    id: uuid.UUID
    name: str
    station_id: str
    charger_config_id: uuid.UUID
    backoffice_config_id: uuid.UUID
    status: str
    error_message: str | None
    connected_at: datetime | None
    disconnected_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConnectionStatusResponse(BaseModel):
    id: uuid.UUID
    station_id: str
    ocpp_version: str
    connected: bool
    booted: bool
    evses: list[dict]
