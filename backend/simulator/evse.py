from pydantic import BaseModel


class ConnectorState(BaseModel):
    connector_id: int
    connector_type: str = "sType2"


class EVSEState(BaseModel):
    evse_id: int
    status: str = "Available"  # Available, Occupied, Reserved, Unavailable, Faulted
    connectors: list[ConnectorState] = []
    active_transaction_id: str | None = None
