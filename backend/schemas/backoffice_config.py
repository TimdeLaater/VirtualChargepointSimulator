import uuid
from datetime import datetime

from pydantic import BaseModel


class BackofficeConfigCreate(BaseModel):
    name: str
    ws_url: str
    security_profile: int = 1
    ca_cert_path: str | None = None


class BackofficeConfigUpdate(BaseModel):
    name: str | None = None
    ws_url: str | None = None
    security_profile: int | None = None
    ca_cert_path: str | None = None


class BackofficeConfigResponse(BaseModel):
    id: uuid.UUID
    name: str
    ws_url: str
    security_profile: int
    ca_cert_path: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
