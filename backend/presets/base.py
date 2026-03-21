from dataclasses import dataclass, field


VariableStore = dict[tuple[str, str, str], str]  # (component, variable, instance) → value


@dataclass(frozen=True)
class ChargerPreset:
    preset_id: str
    display_name: str
    vendor_name: str
    model: str
    firmware_version: str
    evse_count: int
    connectors_per_evse: int
    max_power_w: int
    connector_types: list[dict] = field(default_factory=list)
    variable_store: VariableStore = field(default_factory=dict)
    image: str | None = None  # base64 data URI
