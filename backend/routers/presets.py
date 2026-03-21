from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from backend.presets.registry import get_preset, list_presets

router = APIRouter(prefix="/presets", tags=["presets"])


def _serialize_preset(preset) -> dict:
    d = asdict(preset)
    # Convert tuple keys to serializable format: [{component, variable, instance, value}]
    vs = d.pop("variable_store")
    d["variable_store"] = [
        {"component": k[0], "variable": k[1], "instance": k[2], "value": v}
        for k, v in vs.items()
    ]
    return d


@router.get("")
def get_presets():
    return [_serialize_preset(p) for p in list_presets()]


@router.get("/{preset_id}")
def get_preset_by_id(preset_id: str):
    preset = get_preset(preset_id)
    if not preset:
        raise HTTPException(status_code=404, detail="Preset not found")
    return _serialize_preset(preset)
