from backend.presets.alfen_eve_double_pro import preset as alfen_eve_double_pro
from backend.presets.alfen_eve_single_pro import preset as alfen_eve_single_pro
from backend.presets.base import ChargerPreset
from backend.presets.peblar_commercial import preset as peblar_commercial
from backend.presets.peblar_home import preset as peblar_home

PRESETS: dict[str, ChargerPreset] = {
    p.preset_id: p
    for p in [
        alfen_eve_single_pro,
        alfen_eve_double_pro,
        peblar_home,
        peblar_commercial,
    ]
}


def get_preset(preset_id: str) -> ChargerPreset | None:
    return PRESETS.get(preset_id)


def list_presets() -> list[ChargerPreset]:
    return list(PRESETS.values())
