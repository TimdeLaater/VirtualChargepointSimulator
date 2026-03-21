from typing import Literal

from pydantic import BaseModel


class ArrivalPattern(BaseModel):
    pattern: Literal["flat", "morning_peak", "evening_peak", "custom_curve"]
    window_start: str  # "07:30"
    window_end: str  # "10:00"
    target_occupancy: float  # 0.0–1.0


class FaultEvent(BaseModel):
    at: str  # "09:15" or offset "+00:45"
    station_id: str
    reason_code: str
    duration_minutes: int | None = None


class ScenarioConfig(BaseModel):
    """A scenario describes what should happen over time.

    It targets either a single connection OR a pool — not both.
    These are independent: a scenario on one charger is fully valid.
    """

    name: str
    target_connection_id: str | None = None
    target_pool_id: str | None = None  # Phase 2
    arrivals: ArrivalPattern | None = None
    ev_soc_mean: float = 28.0  # percent
    ev_soc_std: float = 12.0
    session_duration_mean: float = 420.0  # minutes
    session_duration_std: float = 60.0
    faults: list[FaultEvent] = []
    time_compression: float = 1.0  # 1.0 = real time, 10.0 = 10x faster
