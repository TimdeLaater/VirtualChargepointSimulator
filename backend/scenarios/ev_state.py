from pydantic import BaseModel


class EVState(BaseModel):
    """Per-slot simulated EV state. Used by scenario orchestrator in Phase 2."""

    evse_id: int
    starting_soc: float
    target_soc: float = 95.0
    departure_time: str | None = None
    id_token: str = "SIMULATED-EV-001"
    id_token_type: str = "Central"
