import asyncio
import base64
import ssl
import uuid
from datetime import datetime, timezone

import structlog
import websockets
from ocpp.routing import on
from ocpp.v16 import ChargePoint, call, call_result
from ocpp.v16.enums import (
    AuthorizationStatus,
    AvailabilityStatus,
    ChargePointStatus,
    ChargingProfileStatus,
    ClearChargingProfileStatus,
    ConfigurationStatus,
    RegistrationStatus,
    ResetStatus,
    TriggerMessageStatus,
    UnlockStatus,
)

from backend.simulator.base import BaseChargingStation
from backend.simulator.charging_profiles import ChargingProfileStore
from backend.simulator.evse import EVSEState
from backend.simulator.variable_store import VariableStore

logger = structlog.stdlib.get_logger()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


# 1.6 config key → 2.0.1 (component, variable, instance) mapping
_CONFIG_KEY_MAP = {
    "HeartbeatInterval": ("Heartbeat", "Interval", ""),
    "MeterValueSampleInterval": ("SampledDataCtrlr", "TxUpdatedInterval", ""),
    "MeterValuesSampledData": ("SampledDataCtrlr", "TxUpdatedMeasurands", ""),
    "StopTransactionOnInvalidId": ("TxCtrlr", "StopTxOnInvalidId", ""),
    "StopTransactionOnEVSideDisconnect": ("TxCtrlr", "StopTxOnEVSideDisconnect", ""),
    "LocalAuthorizeOffline": ("AuthCtrlr", "LocalAuthorizeOffline", ""),
    "LocalPreAuthorize": ("AuthCtrlr", "LocalPreAuthorize", ""),
    "AuthorizeRemoteTxRequests": ("AuthCtrlr", "Enabled", ""),
}


class ChargingStationV16(BaseChargingStation):
    """OCPP 1.6 charging station simulator."""

    def __init__(
        self,
        station_id: str,
        vendor_name: str,
        model: str,
        serial_number: str,
        firmware_version: str,
        evse_states: list[EVSEState],
        variable_store: VariableStore,
        profile_store: ChargingProfileStore | None = None,
    ):
        super().__init__(
            station_id=station_id,
            evse_states=evse_states,
            variable_store=variable_store,
            profile_store=profile_store or ChargingProfileStore(),
        )
        self.vendor_name = vendor_name
        self.model = model
        self.serial_number = serial_number
        self.firmware_version = firmware_version
        self._cp: ChargePoint | None = None
        self._ws = None
        self._heartbeat_task: asyncio.Task | None = None
        self._meter_tasks: dict[int, asyncio.Task] = {}
        # 1.6 uses integer transaction IDs from the CSMS
        self._csms_transaction_ids: dict[int, int] = {}  # evse_id → csms transaction id

    @property
    def ocpp_version(self) -> str:
        return "1.6"

    # ── Connection ──────────────────────────────────────────────────

    async def connect(self, ws_url: str, **credentials) -> None:
        url = f"{ws_url}/{self.station_id}"
        ssl_ctx = None
        extra_headers = {}

        security_profile = credentials.get("security_profile", 1)
        if ws_url.startswith("wss"):
            ssl_ctx = ssl.create_default_context()
            ca_cert = credentials.get("ca_cert_path")
            if ca_cert:
                ssl_ctx.load_verify_locations(ca_cert)

        if security_profile == 2:
            client_cert = credentials.get("client_cert_path")
            client_key = credentials.get("client_key_path")
            if client_cert and client_key and ssl_ctx:
                ssl_ctx.load_cert_chain(client_cert, client_key)
        else:
            user = credentials.get("basic_auth_user")
            password = credentials.get("basic_auth_password")
            if user and password:
                token = base64.b64encode(f"{user}:{password}".encode()).decode()
                extra_headers["Authorization"] = f"Basic {token}"

        self._ws = await websockets.connect(
            url,
            subprotocols=["ocpp1.6"],
            ssl=ssl_ctx,
            additional_headers=extra_headers if extra_headers else None,
        )
        self._cp = _ChargePointHandler16(self.station_id, self._ws, self)
        self.connected = True
        asyncio.create_task(self._run())

    async def _run(self):
        # Start the receive loop FIRST so responses can be routed
        recv_task = asyncio.create_task(self._cp.start())
        try:
            await self._boot()
            await recv_task
        except websockets.exceptions.ConnectionClosed:
            await logger.ainfo("ws_closed", station_id=self.station_id)
        except Exception:
            await logger.aexception("ws_error", station_id=self.station_id)
        finally:
            recv_task.cancel()
            self.connected = False
            self.booted = False

    async def disconnect(self) -> None:
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        for task in self._meter_tasks.values():
            task.cancel()
        self._meter_tasks.clear()
        if self._ws:
            await self._ws.close()
        self.connected = False
        self.booted = False

    # ── Boot sequence ───────────────────────────────────────────────

    async def _boot(self):
        response = await self._cp.call(
            call.BootNotification(
                charge_point_vendor=self.vendor_name,
                charge_point_model=self.model,
                charge_point_serial_number=self.serial_number,
                firmware_version=self.firmware_version,
            )
        )
        if response.status == RegistrationStatus.accepted:
            self.booted = True
            interval = response.interval
            self.variable_store.set("Heartbeat", "Interval", str(interval))
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(interval))
            # Send StatusNotification for connector 0 (station) + all connectors
            await self._cp.call(
                call.StatusNotification(
                    connector_id=0,
                    error_code="NoError",
                    status=ChargePointStatus.available,
                )
            )
            for evse in self.evse_states:
                for conn in evse.connectors:
                    await self._cp.call(
                        call.StatusNotification(
                            connector_id=conn.connector_id,
                            error_code="NoError",
                            status=ChargePointStatus.available,
                        )
                    )
            await logger.ainfo("boot_accepted", station_id=self.station_id)
        elif response.status == RegistrationStatus.pending:
            await asyncio.sleep(response.interval)
            await self._boot()
        else:
            await logger.awarning("boot_rejected", station_id=self.station_id)

    async def _heartbeat_loop(self, interval: int):
        while True:
            await asyncio.sleep(interval)
            try:
                await self._cp.call(call.Heartbeat())
            except Exception:
                await logger.aexception("heartbeat_failed", station_id=self.station_id)

    # ── Session management ──────────────────────────────────────────

    async def start_session(
        self, evse_id: int, id_token: str, id_token_type: str, starting_soc: float = 0
    ) -> dict:
        evse = self.get_evse_state(evse_id)
        if not evse:
            return {"error": f"EVSE {evse_id} not found"}
        if evse.active_transaction_id:
            return {"error": f"EVSE {evse_id} already has active transaction"}

        connector_id = evse.connectors[0].connector_id if evse.connectors else 1

        # Authorize
        auth_response = await self._cp.call(call.Authorize(id_tag=id_token))
        if auth_response.id_tag_info["status"] != AuthorizationStatus.accepted:
            return {"error": "Authorization rejected", "status": auth_response.id_tag_info["status"]}

        # StatusNotification → Preparing → Charging
        await self._cp.call(
            call.StatusNotification(
                connector_id=connector_id,
                error_code="NoError",
                status=ChargePointStatus.preparing,
            )
        )

        # StartTransaction
        tx_id = str(uuid.uuid4())
        evse.active_transaction_id = tx_id
        evse.status = "Occupied"
        evse.id_token = id_token
        evse.id_token_type = id_token_type
        evse.current_soc = starting_soc
        evse.current_energy_kwh = 0.0
        evse.session_started_at = _now_iso()

        start_response = await self._cp.call(
            call.StartTransaction(
                connector_id=connector_id,
                id_tag=id_token,
                meter_start=0,
                timestamp=_now_iso(),
            )
        )
        # Store the CSMS-assigned transaction ID
        csms_tx_id = start_response.transaction_id
        self._csms_transaction_ids[evse_id] = csms_tx_id

        await self._cp.call(
            call.StatusNotification(
                connector_id=connector_id,
                error_code="NoError",
                status=ChargePointStatus.charging,
            )
        )

        # Start meter value updates
        interval_str = self.variable_store.get("SampledDataCtrlr", "TxUpdatedInterval")[1]
        interval = int(interval_str) if interval_str else 30
        self._meter_tasks[evse_id] = asyncio.create_task(
            self._meter_loop(evse, connector_id, interval)
        )

        return {"transaction_id": tx_id, "csms_transaction_id": csms_tx_id, "evse_id": evse_id, "status": "started"}

    async def stop_session(self, evse_id: int, reason: str = "Local") -> dict:
        evse = self.get_evse_state(evse_id)
        if not evse or not evse.active_transaction_id:
            return {"error": f"No active transaction on EVSE {evse_id}"}

        connector_id = evse.connectors[0].connector_id if evse.connectors else 1

        # Stop meter task
        if evse_id in self._meter_tasks:
            self._meter_tasks[evse_id].cancel()
            del self._meter_tasks[evse_id]

        csms_tx_id = self._csms_transaction_ids.pop(evse_id, 0)
        meter_stop = int(evse.current_energy_kwh * 1000)  # Wh

        await self._cp.call(
            call.StopTransaction(
                transaction_id=csms_tx_id,
                id_tag=evse.id_token,
                meter_stop=meter_stop,
                timestamp=_now_iso(),
                reason=reason,
            )
        )

        tx_id = evse.active_transaction_id
        energy = evse.current_energy_kwh
        evse.active_transaction_id = None
        evse.status = "Available"
        evse.id_token = None
        evse.id_token_type = None
        evse.current_power_w = 0.0

        await self._cp.call(
            call.StatusNotification(
                connector_id=connector_id,
                error_code="NoError",
                status=ChargePointStatus.available,
            )
        )

        return {"transaction_id": tx_id, "evse_id": evse_id, "status": "ended", "energy_kwh": energy}

    # ── Meter values ────────────────────────────────────────────────

    async def _meter_loop(self, evse: EVSEState, connector_id: int, interval: int):
        max_power = float(self.variable_store.get("EVSE", "Power", str(evse.evse_id))[1] or 11000)
        ramp_seconds = 90
        elapsed = 0

        while True:
            await asyncio.sleep(interval)
            elapsed += interval

            if elapsed < ramp_seconds:
                raw_power = max_power * (elapsed / ramp_seconds)
            else:
                raw_power = max_power

            limit = self.profile_store.get_limit_for_evse(
                evse.evse_id, datetime.now(timezone.utc)
            )
            power = min(raw_power, limit) if limit is not None else raw_power

            energy_increment = (power * interval) / 3_600_000
            evse.current_power_w = power
            evse.current_energy_kwh += energy_increment

            if evse.current_soc < 100:
                evse.current_soc = min(100, evse.current_soc + (energy_increment / 60) * 100)

            csms_tx_id = self._csms_transaction_ids.get(evse.evse_id)

            await self._cp.call(
                call.MeterValues(
                    connector_id=connector_id,
                    meter_value=[{
                        "timestamp": _now_iso(),
                        "sampledValue": [
                            {"value": str(round(evse.current_energy_kwh, 3)), "context": "Sample.Periodic", "measurand": "Energy.Active.Import.Register", "unit": "kWh"},
                            {"value": str(round(evse.current_power_w, 1)), "context": "Sample.Periodic", "measurand": "Power.Active.Import", "unit": "W"},
                            {"value": str(round(evse.current_soc, 1)), "context": "Sample.Periodic", "measurand": "SoC", "unit": "Percent"},
                        ],
                    }],
                    transaction_id=csms_tx_id,
                )
            )

    # ── Raw message / Faults ────────────────────────────────────────

    async def send_raw(self, action: str, payload: dict) -> dict:
        if not self._cp:
            return {"error": "Not connected"}
        # Look up the call class dynamically
        call_cls = getattr(call, action, None)
        if not call_cls:
            return {"error": f"Unknown action: {action}"}
        response = await self._cp.call(call_cls(**payload))
        return response.__dict__ if hasattr(response, "__dict__") else {}

    async def inject_fault(self, evse_id: int, connector_id: int, reason_code: str) -> None:
        evse = self.get_evse_state(evse_id)
        if evse:
            evse.status = "Faulted"
        await self._cp.call(
            call.StatusNotification(
                connector_id=connector_id,
                error_code=reason_code,
                status=ChargePointStatus.faulted,
            )
        )

    async def recover_fault(self, evse_id: int, connector_id: int) -> None:
        evse = self.get_evse_state(evse_id)
        if evse:
            evse.status = "Available"
        await self._cp.call(
            call.StatusNotification(
                connector_id=connector_id,
                error_code="NoError",
                status=ChargePointStatus.available,
            )
        )


class _ChargePointHandler16(ChargePoint):
    """Inner class extending ocpp.v16.ChargePoint with CSMS-initiated handlers."""

    def __init__(self, station_id: str, ws, station: ChargingStationV16):
        super().__init__(station_id, ws)
        self._station = station

    async def call(self, payload, suppress=True, unique_id=None):
        action = payload.__class__.__name__
        msg_id = unique_id or str(uuid.uuid4())
        if self._station._message_log:
            await self._station._message_log.log(
                direction="Outbox", action=action, message_id=msg_id,
                payload=payload.__dict__ if hasattr(payload, "__dict__") else {},
            )
        response = await super().call(payload, suppress=suppress, unique_id=msg_id)
        if self._station._message_log:
            await self._station._message_log.log(
                direction="Inbox", action=f"{action}Response", message_id=msg_id,
                payload=response.__dict__ if hasattr(response, "__dict__") else {},
            )
        return response

    async def route_message(self, raw_msg):
        """Override to log CSMS-initiated messages."""
        import json
        try:
            msg = json.loads(raw_msg)
        except (json.JSONDecodeError, TypeError):
            return await super().route_message(raw_msg)

        if isinstance(msg, list) and len(msg) >= 3:
            msg_type = msg[0]
            if msg_type == 2:  # Call (CSMS → charger)
                msg_id, action, payload = msg[1], msg[2], msg[3] if len(msg) > 3 else {}
                if self._station._message_log:
                    await self._station._message_log.log(
                        direction="Inbox", action=action, message_id=msg_id,
                        payload=payload,
                    )

        await super().route_message(raw_msg)

    async def _send(self, message):
        """Override to log outgoing responses to CSMS-initiated calls."""
        import json
        try:
            msg = json.loads(message)
        except (json.JSONDecodeError, TypeError):
            return await super()._send(message)

        if isinstance(msg, list) and len(msg) >= 2:
            msg_type = msg[0]
            if msg_type == 3:  # CallResult (charger → CSMS response)
                msg_id, payload = msg[1], msg[2] if len(msg) > 2 else {}
                if self._station._message_log:
                    await self._station._message_log.log(
                        direction="Outbox", action="Response", message_id=msg_id,
                        payload=payload,
                    )

        await super()._send(message)

    @on("GetConfiguration")
    async def on_get_configuration(self, key=None, **kwargs):
        config_keys = []
        store = self._station.variable_store
        for config_key, (comp, var, inst) in _CONFIG_KEY_MAP.items():
            if key and config_key not in key:
                continue
            _, value = store.get(comp, var, inst)
            config_keys.append({"key": config_key, "readonly": False, "value": value})
        return call_result.GetConfiguration(configuration_key=config_keys)

    @on("ChangeConfiguration")
    async def on_change_configuration(self, key, value, **kwargs):
        if key in _CONFIG_KEY_MAP:
            comp, var, inst = _CONFIG_KEY_MAP[key]
            self._station.variable_store.set(comp, var, value, inst)

            if key == "HeartbeatInterval" and self._station._heartbeat_task:
                self._station._heartbeat_task.cancel()
                self._station._heartbeat_task = asyncio.create_task(
                    self._station._heartbeat_loop(int(value))
                )

            return call_result.ChangeConfiguration(status=ConfigurationStatus.accepted)
        return call_result.ChangeConfiguration(status=ConfigurationStatus.not_supported)

    @on("SetChargingProfile")
    async def on_set_charging_profile(self, connector_id, cs_charging_profiles, **kwargs):
        self._station.profile_store.set_profile(connector_id, cs_charging_profiles)
        return call_result.SetChargingProfile(status=ChargingProfileStatus.accepted)

    @on("ClearChargingProfile")
    async def on_clear_charging_profile(self, **kwargs):
        connector_id = kwargs.get("connector_id")
        self._station.profile_store.clear_profile(connector_id)
        return call_result.ClearChargingProfile(status=ClearChargingProfileStatus.accepted)

    @on("RemoteStartTransaction")
    async def on_remote_start(self, id_tag, connector_id=None, **kwargs):
        target_evse = None
        if connector_id:
            for evse in self._station.evse_states:
                for conn in evse.connectors:
                    if conn.connector_id == connector_id:
                        target_evse = evse.evse_id
                        break
        if not target_evse and self._station.evse_states:
            target_evse = self._station.evse_states[0].evse_id

        if target_evse:
            asyncio.create_task(self._station.start_session(target_evse, id_tag, "Central"))
            return call_result.RemoteStartTransaction(status="Accepted")
        return call_result.RemoteStartTransaction(status="Rejected")

    @on("RemoteStopTransaction")
    async def on_remote_stop(self, transaction_id, **kwargs):
        # Find by CSMS transaction ID
        for evse_id, csms_id in self._station._csms_transaction_ids.items():
            if csms_id == transaction_id:
                asyncio.create_task(self._station.stop_session(evse_id, "Remote"))
                return call_result.RemoteStopTransaction(status="Accepted")
        return call_result.RemoteStopTransaction(status="Rejected")

    @on("ChangeAvailability")
    async def on_change_availability(self, connector_id, type, **kwargs):
        if connector_id == 0:
            # Station-level
            for evse in self._station.evse_states:
                evse.status = "Unavailable" if type == "Inoperative" else "Available"
        else:
            for evse in self._station.evse_states:
                for conn in evse.connectors:
                    if conn.connector_id == connector_id:
                        evse.status = "Unavailable" if type == "Inoperative" else "Available"
        return call_result.ChangeAvailability(status=AvailabilityStatus.accepted)

    @on("Reset")
    async def on_reset(self, type, **kwargs):
        for evse in self._station.evse_states:
            if evse.active_transaction_id:
                await self._station.stop_session(evse.evse_id, "Reboot")
        asyncio.create_task(self._station._boot())
        return call_result.Reset(status=ResetStatus.accepted)

    @on("UnlockConnector")
    async def on_unlock_connector(self, connector_id, **kwargs):
        for evse in self._station.evse_states:
            for conn in evse.connectors:
                if conn.connector_id == connector_id and evse.active_transaction_id:
                    return call_result.UnlockConnector(status=UnlockStatus.unlock_failed)
        return call_result.UnlockConnector(status=UnlockStatus.unlocked)

    @on("TriggerMessage")
    async def on_trigger_message(self, requested_message, connector_id=None, **kwargs):
        if requested_message == "BootNotification":
            asyncio.create_task(self._station._boot())
        elif requested_message == "StatusNotification":
            for evse in self._station.evse_states:
                for conn in evse.connectors:
                    if connector_id and conn.connector_id != connector_id:
                        continue
                    await self.call(
                        call.StatusNotification(
                            connector_id=conn.connector_id,
                            error_code="NoError",
                            status=evse.status,
                        )
                    )
        elif requested_message == "Heartbeat":
            await self.call(call.Heartbeat())
        elif requested_message == "MeterValues":
            for evse in self._station.evse_states:
                if connector_id:
                    match = any(c.connector_id == connector_id for c in evse.connectors)
                    if not match:
                        continue
                cid = connector_id or (evse.connectors[0].connector_id if evse.connectors else 1)
                await self.call(
                    call.MeterValues(
                        connector_id=cid,
                        meter_value=[{
                            "timestamp": _now_iso(),
                            "sampledValue": [
                                {"value": str(round(evse.current_energy_kwh, 3)), "measurand": "Energy.Active.Import.Register"},
                            ],
                        }],
                    )
                )
        else:
            return call_result.TriggerMessage(status=TriggerMessageStatus.not_implemented)

        return call_result.TriggerMessage(status=TriggerMessageStatus.accepted)
