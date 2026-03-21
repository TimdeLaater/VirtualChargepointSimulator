from pydantic import BaseModel


class ConnectorState(BaseModel):
    connector_id: int
    connector_type: str = "sType2"
    # 1.6 uses per-connector status; 2.0.1 uses per-EVSE status
    # We track both — the version-specific class reads the right one
    status: str = "Available"


class EVSEState(BaseModel):
    evse_id: int
    status: str = "Available"  # Available, Occupied, Reserved, Unavailable, Faulted
    connectors: list[ConnectorState] = []
    active_transaction_id: str | None = None
    # Session tracking
    id_token: str | None = None
    id_token_type: str | None = None
    current_energy_kwh: float = 0.0
    current_power_w: float = 0.0
    current_soc: float = 0.0
    session_started_at: str | None = None
