import uuid
from datetime import datetime

from pydantic import BaseModel


class ChargerConfigCreate(BaseModel):
    name: str
    preset_id: str = "custom"
    ocpp_version: str = "2.0.1"
    vendor_name: str
    model: str
    serial_number: str
    firmware_version: str
    evse_count: int
    connectors_per_evse: int
    connector_types: list[dict] = []
    variable_store: dict = {}
    image: str | None = None


class ChargerConfigUpdate(BaseModel):
    name: str | None = None
    vendor_name: str | None = None
    model: str | None = None
    serial_number: str | None = None
    firmware_version: str | None = None
    evse_count: int | None = None
    connectors_per_evse: int | None = None
    connector_types: list[dict] | None = None
    variable_store: dict | None = None
    image: str | None = None


class ChargerConfigResponse(BaseModel):
    id: uuid.UUID
    name: str
    preset_id: str
    ocpp_version: str
    vendor_name: str
    model: str
    serial_number: str
    firmware_version: str
    evse_count: int
    connectors_per_evse: int
    connector_types: list[dict]
    variable_store: dict
    image: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
