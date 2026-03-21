from ocpp.v201.enums import (
    GetVariableStatusEnumType,
    SetVariableStatusEnumType,
)


class VariableStore:
    """In-memory store for OCPP 2.0.1 component/variable/instance values."""

    def __init__(self, initial: dict[tuple[str, str, str], str] | None = None):
        # Key: (component_name, variable_name, instance)
        self._store: dict[tuple[str, str, str], str] = dict(initial) if initial else {}

    def get(self, component: str, variable: str, instance: str = "") -> tuple[str, str]:
        """Returns (status, value)."""
        key = (component, variable, instance)
        if key in self._store:
            return GetVariableStatusEnumType.accepted, self._store[key]
        return GetVariableStatusEnumType.unknown_variable, ""

    def set(self, component: str, variable: str, value: str, instance: str = "") -> str:
        """Returns status string."""
        key = (component, variable, instance)
        self._store[key] = value
        return SetVariableStatusEnumType.accepted

    def get_all(self) -> dict[tuple[str, str, str], str]:
        return dict(self._store)

    def to_serializable(self) -> list[dict]:
        """Convert to JSON-serializable format for API responses."""
        return [
            {"component": k[0], "variable": k[1], "instance": k[2], "value": v}
            for k, v in self._store.items()
        ]
