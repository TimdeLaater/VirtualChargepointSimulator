from abc import ABC, abstractmethod

from backend.simulator.charging_profiles import ChargingProfileStore
from backend.simulator.evse import EVSEState
from backend.simulator.message_log import MessageRingBuffer
from backend.simulator.variable_store import VariableStore


class BaseChargingStation(ABC):
    """Abstract interface that both v1.6 and v2.0.1 implementations share.

    The engine and API interact with this interface only — they never
    need to know which OCPP version is running underneath.
    """

    def __init__(
        self,
        station_id: str,
        evse_states: list[EVSEState],
        variable_store: VariableStore,
        profile_store: ChargingProfileStore,
    ):
        self.station_id = station_id
        self.evse_states = evse_states
        self.variable_store = variable_store
        self.profile_store = profile_store
        self.connected = False
        self.booted = False
        self.seq_no = 0
        self._message_log: MessageRingBuffer | None = None

    @property
    @abstractmethod
    def ocpp_version(self) -> str: ...

    @abstractmethod
    async def connect(self, ws_url: str, **credentials) -> None:
        """Open WebSocket and run the boot sequence."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Gracefully close the WebSocket connection."""

    @abstractmethod
    async def start_session(
        self, evse_id: int, id_token: str, id_token_type: str, starting_soc: float = 0
    ) -> dict:
        """Authorize and start a charging session. Returns session info."""

    @abstractmethod
    async def stop_session(self, evse_id: int, reason: str = "Local") -> dict:
        """Stop an active charging session. Returns session info."""

    @abstractmethod
    async def send_raw(self, action: str, payload: dict) -> dict:
        """Send an arbitrary OCPP message."""

    @abstractmethod
    async def inject_fault(
        self, evse_id: int, connector_id: int, reason_code: str
    ) -> None:
        """Trigger a fault on a connector."""

    @abstractmethod
    async def recover_fault(self, evse_id: int, connector_id: int) -> None:
        """Recover a faulted connector."""

    def get_evse_state(self, evse_id: int) -> EVSEState | None:
        for evse in self.evse_states:
            if evse.evse_id == evse_id:
                return evse
        return None

    def get_status_summary(self) -> dict:
        return {
            "station_id": self.station_id,
            "ocpp_version": self.ocpp_version,
            "connected": self.connected,
            "booted": self.booted,
            "evses": [e.model_dump() for e in self.evse_states],
        }
