import structlog

from backend.simulator.base import BaseChargingStation
from backend.simulator.charging_profiles import ChargingProfileStore
from backend.simulator.charging_station_v16 import ChargingStationV16
from backend.simulator.charging_station_v201 import ChargingStationV201
from backend.simulator.evse import ConnectorState, EVSEState
from backend.simulator.message_log import MessageRingBuffer
from backend.simulator.variable_store import VariableStore

logger = structlog.stdlib.get_logger()


class SimulatorEngine:
    """Manages all active charging station connections.

    Registered in FastAPI app state during lifespan. The API layer
    interacts with stations only through this engine.
    """

    def __init__(self):
        self._stations: dict[str, BaseChargingStation] = {}  # connection_id → station

    def get_station(self, connection_id: str) -> BaseChargingStation | None:
        return self._stations.get(connection_id)

    def list_stations(self) -> dict[str, dict]:
        return {cid: s.get_status_summary() for cid, s in self._stations.items()}

    async def start_connection(
        self,
        connection_id: str,
        station_id: str,
        ocpp_version: str,
        vendor_name: str,
        model: str,
        serial_number: str,
        firmware_version: str,
        evse_count: int,
        connectors_per_evse: int,
        connector_types: list[dict],
        variable_store_data: dict,
        ws_url: str,
        **credentials,
    ) -> BaseChargingStation:
        # Build EVSE states
        evses = []
        for evse_idx in range(1, evse_count + 1):
            connectors = []
            for conn_idx in range(1, connectors_per_evse + 1):
                ct = "sType2"
                for ct_entry in connector_types:
                    if ct_entry.get("evse_id") == evse_idx and ct_entry.get("connector_id") == conn_idx:
                        ct = ct_entry.get("type", "sType2")
                connectors.append(ConnectorState(connector_id=conn_idx, connector_type=ct))
            evses.append(EVSEState(evse_id=evse_idx, connectors=connectors))

        # Build variable store from serialized format
        vs = VariableStore()
        if isinstance(variable_store_data, dict):
            for key, value in variable_store_data.items():
                # Handle both tuple-key format and serialized list format
                if isinstance(key, (list, tuple)) and len(key) == 3:
                    vs.set(key[0], key[1], value, key[2])
        elif isinstance(variable_store_data, list):
            for item in variable_store_data:
                vs.set(item["component"], item["variable"], item["value"], item.get("instance", ""))

        profile_store = ChargingProfileStore()

        # Create the right version
        if ocpp_version == "1.6":
            station = ChargingStationV16(
                station_id=station_id,
                vendor_name=vendor_name,
                model=model,
                serial_number=serial_number,
                firmware_version=firmware_version,
                evse_states=evses,
                variable_store=vs,
                profile_store=profile_store,
            )
        else:
            station = ChargingStationV201(
                station_id=station_id,
                vendor_name=vendor_name,
                model=model,
                serial_number=serial_number,
                firmware_version=firmware_version,
                evse_states=evses,
                variable_store=vs,
                profile_store=profile_store,
            )

        station._message_log = MessageRingBuffer(connection_id, station_id)
        self._stations[connection_id] = station

        await station.connect(ws_url, **credentials)
        await logger.ainfo(
            "connection_started",
            connection_id=connection_id,
            station_id=station_id,
            ocpp_version=ocpp_version,
        )
        return station

    async def stop_connection(self, connection_id: str) -> None:
        station = self._stations.pop(connection_id, None)
        if station:
            await station.disconnect()
            await logger.ainfo("connection_stopped", connection_id=connection_id)

    async def shutdown_all(self) -> None:
        for connection_id in list(self._stations.keys()):
            await self.stop_connection(connection_id)
        await logger.ainfo("all_connections_stopped")
