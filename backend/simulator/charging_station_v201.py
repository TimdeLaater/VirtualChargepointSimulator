import asyncio
import base64
import ssl
import uuid
from datetime import datetime, timezone

import structlog
import websockets
from ocpp.routing import on
from ocpp.v201 import ChargePoint, call, call_result
from ocpp.v201.enums import (
    AuthorizationStatusEnumType,
    ChangeAvailabilityStatusEnumType,
    ChargingProfileStatusEnumType,
    ClearChargingProfileStatusEnumType,
    ConnectorStatusEnumType,
    GetVariableStatusEnumType,
    RegistrationStatusEnumType,
    ResetStatusEnumType,
    TransactionEventEnumType,
    TriggerMessageStatusEnumType,
    UnlockStatusEnumType,
)

from backend.simulator.base import BaseChargingStation
from backend.simulator.charging_profiles import ChargingProfileStore
from backend.simulator.evse import EVSEState
from backend.simulator.variable_store import VariableStore

logger = structlog.stdlib.get_logger()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class ChargingStationV201(BaseChargingStation):
    """OCPP 2.0.1 charging station simulator."""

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
        self._message_callback = None  # set by engine for logging

    @property
    def ocpp_version(self) -> str:
        return "2.0.1"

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
            subprotocols=["ocpp2.0.1"],
            ssl=ssl_ctx,
            additional_headers=extra_headers if extra_headers else None,
        )
        self._cp = _ChargePointHandler(self.station_id, self._ws, self)
        self.connected = True

        # Start the message loop in background
        asyncio.create_task(self._run())

    async def _run(self):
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
                charging_station={
                    "model": self.model,
                    "vendorName": self.vendor_name,
                    "serialNumber": self.serial_number,
                    "firmwareVersion": self.firmware_version,
                },
                reason="PowerUp",
            )
        )
        if response.status == RegistrationStatusEnumType.accepted:
            self.booted = True
            interval = response.interval
            self.variable_store.set("Heartbeat", "Interval", str(interval))
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(interval))
            # Send StatusNotification for all EVSEs
            for evse in self.evse_states:
                for conn in evse.connectors:
                    await self._cp.call(
                        call.StatusNotification(
                            timestamp=_now_iso(),
                            connector_status=ConnectorStatusEnumType.available,
                            evse_id=evse.evse_id,
                            connector_id=conn.connector_id,
                        )
                    )
            await logger.ainfo("boot_accepted", station_id=self.station_id)
        elif response.status == RegistrationStatusEnumType.pending:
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

        # Authorize
        auth_response = await self._cp.call(
            call.Authorize(id_token={"idToken": id_token, "type": id_token_type})
        )
        if auth_response.id_token_info["status"] != AuthorizationStatusEnumType.accepted:
            return {"error": "Authorization rejected", "status": auth_response.id_token_info["status"]}

        # StatusNotification → Occupied
        for conn in evse.connectors:
            await self._cp.call(
                call.StatusNotification(
                    timestamp=_now_iso(),
                    connector_status=ConnectorStatusEnumType.occupied,
                    evse_id=evse_id,
                    connector_id=conn.connector_id,
                )
            )

        # TransactionEvent Started
        tx_id = str(uuid.uuid4())
        evse.active_transaction_id = tx_id
        evse.status = "Occupied"
        evse.id_token = id_token
        evse.id_token_type = id_token_type
        evse.current_soc = starting_soc
        evse.current_energy_kwh = 0.0
        evse.session_started_at = _now_iso()

        await self._cp.call(
            call.TransactionEvent(
                event_type=TransactionEventEnumType.started,
                timestamp=_now_iso(),
                trigger_reason="Authorized",
                seq_no=self._next_seq(),
                transaction_info={"transactionId": tx_id, "chargingState": "Charging"},
                evse={"id": evse_id, "connectorId": evse.connectors[0].connector_id},
                id_token={"idToken": id_token, "type": id_token_type},
            )
        )

        # Start meter value updates
        interval_str = self.variable_store.get("SampledDataCtrlr", "TxUpdatedInterval")[1]
        interval = int(interval_str) if interval_str else 30
        self._meter_tasks[evse_id] = asyncio.create_task(
            self._meter_loop(evse, interval)
        )

        return {"transaction_id": tx_id, "evse_id": evse_id, "status": "started"}

    async def stop_session(self, evse_id: int, reason: str = "Local") -> dict:
        evse = self.get_evse_state(evse_id)
        if not evse or not evse.active_transaction_id:
            return {"error": f"No active transaction on EVSE {evse_id}"}

        # Stop meter task
        if evse_id in self._meter_tasks:
            self._meter_tasks[evse_id].cancel()
            del self._meter_tasks[evse_id]

        # TransactionEvent Ended
        await self._cp.call(
            call.TransactionEvent(
                event_type=TransactionEventEnumType.ended,
                timestamp=_now_iso(),
                trigger_reason="StopAuthorized",
                seq_no=self._next_seq(),
                transaction_info={
                    "transactionId": evse.active_transaction_id,
                    "stoppedReason": reason,
                    "chargingState": "Idle",
                },
                evse={"id": evse_id, "connectorId": evse.connectors[0].connector_id},
                meter_value=[self._build_meter_value(evse)],
            )
        )

        tx_id = evse.active_transaction_id
        evse.active_transaction_id = None
        evse.status = "Available"
        evse.id_token = None
        evse.id_token_type = None
        evse.current_power_w = 0.0

        # StatusNotification → Available
        for conn in evse.connectors:
            await self._cp.call(
                call.StatusNotification(
                    timestamp=_now_iso(),
                    connector_status=ConnectorStatusEnumType.available,
                    evse_id=evse_id,
                    connector_id=conn.connector_id,
                )
            )

        return {"transaction_id": tx_id, "evse_id": evse_id, "status": "ended", "energy_kwh": evse.current_energy_kwh}

    # ── Meter values ────────────────────────────────────────────────

    async def _meter_loop(self, evse: EVSEState, interval: int):
        max_power = float(self.variable_store.get("EVSE", "Power", str(evse.evse_id))[1] or 11000)
        ramp_seconds = 90
        elapsed = 0

        while True:
            await asyncio.sleep(interval)
            elapsed += interval

            # Realistic power curve: ramp up, hold at max, respect profile limits
            if elapsed < ramp_seconds:
                raw_power = max_power * (elapsed / ramp_seconds)
            else:
                raw_power = max_power

            # Apply charging profile limit
            limit = self.profile_store.get_limit_for_evse(
                evse.evse_id, datetime.now(timezone.utc)
            )
            power = min(raw_power, limit) if limit is not None else raw_power

            energy_increment = (power * interval) / 3_600_000  # kWh
            evse.current_power_w = power
            evse.current_energy_kwh += energy_increment

            # SoC estimate (assuming 60 kWh battery)
            if evse.current_soc < 100:
                evse.current_soc = min(100, evse.current_soc + (energy_increment / 60) * 100)

            # Send MeterValues
            await self._cp.call(
                call.MeterValues(
                    evse_id=evse.evse_id,
                    meter_value=[self._build_meter_value(evse)],
                )
            )

            # TransactionEvent Updated
            await self._cp.call(
                call.TransactionEvent(
                    event_type=TransactionEventEnumType.updated,
                    timestamp=_now_iso(),
                    trigger_reason="MeterValuePeriodic",
                    seq_no=self._next_seq(),
                    transaction_info={
                        "transactionId": evse.active_transaction_id,
                        "chargingState": "Charging",
                    },
                    meter_value=[self._build_meter_value(evse)],
                )
            )

    def _build_meter_value(self, evse: EVSEState) -> dict:
        phases_str = self.variable_store.get("EVSE", "SupplyPhases", str(evse.evse_id))[1]
        phases = int(phases_str) if phases_str else 3
        voltage = 230
        current = evse.current_power_w / (voltage * phases) if phases > 0 else 0

        return {
            "timestamp": _now_iso(),
            "sampledValue": [
                {"value": round(evse.current_energy_kwh, 3), "measurand": "Energy.Active.Import.Register", "unitOfMeasure": {"unit": "kWh"}},
                {"value": round(evse.current_power_w, 1), "measurand": "Power.Active.Import", "unitOfMeasure": {"unit": "W"}},
                {"value": round(current, 2), "measurand": "Current.Import", "unitOfMeasure": {"unit": "A"}},
                {"value": round(evse.current_soc, 1), "measurand": "SoC", "unitOfMeasure": {"unit": "Percent"}},
            ],
        }

    # ── Raw message ─────────────────────────────────────────────────

    async def send_raw(self, action: str, payload: dict) -> dict:
        if not self._cp:
            return {"error": "Not connected"}
        call_cls = getattr(call, action, None)
        if not call_cls:
            return {"error": f"Unknown action: {action}"}
        response = await self._cp.call(call_cls(**payload))
        return response.__dict__ if hasattr(response, "__dict__") else {}

    # ── Fault injection ─────────────────────────────────────────────

    async def inject_fault(self, evse_id: int, connector_id: int, reason_code: str) -> None:
        evse = self.get_evse_state(evse_id)
        if evse:
            evse.status = "Faulted"
        await self._cp.call(
            call.StatusNotification(
                timestamp=_now_iso(),
                connector_status=ConnectorStatusEnumType.faulted,
                evse_id=evse_id,
                connector_id=connector_id,
            )
        )

    async def recover_fault(self, evse_id: int, connector_id: int) -> None:
        evse = self.get_evse_state(evse_id)
        if evse:
            evse.status = "Available"
        await self._cp.call(
            call.StatusNotification(
                timestamp=_now_iso(),
                connector_status=ConnectorStatusEnumType.available,
                evse_id=evse_id,
                connector_id=connector_id,
            )
        )

    # ── Helpers ─────────────────────────────────────────────────────

    def _next_seq(self) -> int:
        seq = self.seq_no
        self.seq_no += 1
        return seq


class _ChargePointHandler(ChargePoint):
    """Inner class that extends ocpp.v201.ChargePoint with CSMS-initiated handlers."""

    def __init__(self, station_id: str, ws, station: ChargingStationV201):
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
        import json
        try:
            msg = json.loads(raw_msg)
        except (json.JSONDecodeError, TypeError):
            return await super().route_message(raw_msg)
        if isinstance(msg, list) and len(msg) >= 3 and msg[0] == 2:
            msg_id, action, payload = msg[1], msg[2], msg[3] if len(msg) > 3 else {}
            if self._station._message_log:
                await self._station._message_log.log(
                    direction="Inbox", action=action, message_id=msg_id, payload=payload,
                )
        await super().route_message(raw_msg)

    async def _send(self, message):
        import json
        try:
            msg = json.loads(message)
        except (json.JSONDecodeError, TypeError):
            return await super()._send(message)
        if isinstance(msg, list) and len(msg) >= 2 and msg[0] == 3:
            msg_id, payload = msg[1], msg[2] if len(msg) > 2 else {}
            if self._station._message_log:
                await self._station._message_log.log(
                    direction="Outbox", action="Response", message_id=msg_id, payload=payload,
                )
        await super()._send(message)

    @on("GetVariables")
    async def on_get_variables(self, get_variable_data, **kwargs):
        results = []
        for item in get_variable_data:
            comp = item["component"]["name"]
            var = item["variable"]["name"]
            instance = item.get("variable", {}).get("instance", "")
            status, value = self._station.variable_store.get(comp, var, instance)
            results.append({
                "attributeStatus": status,
                "component": item["component"],
                "variable": item["variable"],
                "attributeValue": value,
            })
        return call_result.GetVariables(get_variable_result=results)

    @on("SetVariables")
    async def on_set_variables(self, set_variable_data, **kwargs):
        results = []
        for item in set_variable_data:
            comp = item["component"]["name"]
            var = item["variable"]["name"]
            instance = item.get("variable", {}).get("instance", "")
            value = item.get("attributeValue", "")
            status = self._station.variable_store.set(comp, var, value, instance)

            # Live-update heartbeat interval if changed
            if comp == "Heartbeat" and var == "Interval" and self._station._heartbeat_task:
                self._station._heartbeat_task.cancel()
                self._station._heartbeat_task = asyncio.create_task(
                    self._station._heartbeat_loop(int(value))
                )

            results.append({
                "attributeStatus": status,
                "component": item["component"],
                "variable": item["variable"],
            })
        return call_result.SetVariables(set_variable_result=results)

    @on("SetChargingProfile")
    async def on_set_charging_profile(self, evse_id, charging_profile, **kwargs):
        status = self._station.profile_store.set_profile(evse_id, charging_profile)
        return call_result.SetChargingProfile(
            status=ChargingProfileStatusEnumType.accepted
        )

    @on("GetChargingProfiles")
    async def on_get_charging_profiles(self, request_id, charging_profile, **kwargs):
        evse_id = charging_profile.get("evseId")
        profiles = self._station.profile_store.get_profiles(evse_id)
        # Report profiles via NotifyChargingProfilesRequest would be proper,
        # but for simplicity we accept the request
        return call_result.GetChargingProfiles(status="Accepted")

    @on("ClearChargingProfile")
    async def on_clear_charging_profile(self, **kwargs):
        evse_id = kwargs.get("evse_id")
        profile_id = kwargs.get("charging_profile_id")
        self._station.profile_store.clear_profile(evse_id, profile_id)
        return call_result.ClearChargingProfile(
            status=ClearChargingProfileStatusEnumType.accepted
        )

    @on("RequestStartTransaction")
    async def on_request_start(self, id_token, evse_id=None, **kwargs):
        target_evse = evse_id or (self._station.evse_states[0].evse_id if self._station.evse_states else None)
        if target_evse:
            asyncio.create_task(
                self._station.start_session(
                    target_evse, id_token["idToken"], id_token.get("type", "Central")
                )
            )
            return call_result.RequestStartTransaction(status="Accepted")
        return call_result.RequestStartTransaction(status="Rejected")

    @on("RequestStopTransaction")
    async def on_request_stop(self, transaction_id, **kwargs):
        for evse in self._station.evse_states:
            if evse.active_transaction_id == transaction_id:
                asyncio.create_task(self._station.stop_session(evse.evse_id, "Remote"))
                return call_result.RequestStopTransaction(status="Accepted")
        return call_result.RequestStopTransaction(status="Rejected")

    @on("ChangeAvailability")
    async def on_change_availability(self, operational_status, evse=None, **kwargs):
        if evse:
            evse_state = self._station.get_evse_state(evse.get("id", 1))
            if evse_state:
                if operational_status == "Inoperative":
                    evse_state.status = "Unavailable"
                else:
                    evse_state.status = "Available"
        return call_result.ChangeAvailability(
            status=ChangeAvailabilityStatusEnumType.accepted
        )

    @on("Reset")
    async def on_reset(self, type, **kwargs):
        if type == "Immediate":
            # Hard reset: stop all transactions immediately
            for evse in self._station.evse_states:
                if evse.active_transaction_id:
                    await self._station.stop_session(evse.evse_id, "ImmediateReset")
            # Re-boot
            asyncio.create_task(self._station._boot())
        else:
            # Soft reset: finish active transactions then reboot
            for evse in self._station.evse_states:
                if evse.active_transaction_id:
                    await self._station.stop_session(evse.evse_id, "Reboot")
            asyncio.create_task(self._station._boot())
        return call_result.Reset(status=ResetStatusEnumType.accepted)

    @on("UnlockConnector")
    async def on_unlock_connector(self, evse_id, connector_id, **kwargs):
        evse = self._station.get_evse_state(evse_id)
        if evse and evse.active_transaction_id:
            return call_result.UnlockConnector(status=UnlockStatusEnumType.unlock_failed)
        return call_result.UnlockConnector(status=UnlockStatusEnumType.unlocked)

    @on("TriggerMessage")
    async def on_trigger_message(self, requested_message, evse=None, **kwargs):
        evse_id = evse.get("id") if evse else None

        if requested_message == "BootNotification":
            asyncio.create_task(self._station._boot())
        elif requested_message == "StatusNotification":
            targets = [self._station.get_evse_state(evse_id)] if evse_id else self._station.evse_states
            for e in targets:
                if e:
                    for c in e.connectors:
                        await self.call(
                            call.StatusNotification(
                                timestamp=_now_iso(),
                                connector_status=e.status,
                                evse_id=e.evse_id,
                                connector_id=c.connector_id,
                            )
                        )
        elif requested_message == "Heartbeat":
            await self.call(call.Heartbeat())
        elif requested_message == "MeterValues":
            if evse_id:
                e = self._station.get_evse_state(evse_id)
                if e:
                    await self.call(
                        call.MeterValues(
                            evse_id=e.evse_id,
                            meter_value=[self._station._build_meter_value(e)],
                        )
                    )
        else:
            return call_result.TriggerMessage(status=TriggerMessageStatusEnumType.not_implemented)

        return call_result.TriggerMessage(status=TriggerMessageStatusEnumType.accepted)

    @on("GetTransactionStatus")
    async def on_get_transaction_status(self, transaction_id=None, **kwargs):
        ongoing = False
        if transaction_id:
            for evse in self._station.evse_states:
                if evse.active_transaction_id == transaction_id:
                    ongoing = True
                    break
        return call_result.GetTransactionStatus(
            messages_in_queue=False, ongoing_indicator=ongoing
        )
