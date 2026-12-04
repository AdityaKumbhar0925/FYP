from fastapi import APIRouter
from pydantic import BaseModel
import numpy as np

from core.paths import SIMULATIONS_DIR, get_script_path
from core.registry import get_published_scripts, is_published
from core.runner import execute_script_function, inspect_script_metadata

router = APIRouter()


class SignalRequest(BaseModel):
    carrier_freq: float
    message_freq: float
    modulation_index: float
    duration: float = 0.1
    sample_rate: int = 1000


@router.post("/am")
def generate_am(req: SignalRequest):
    t = np.linspace(0, req.duration, int(req.sample_rate * req.duration))
    message = np.cos(2 * np.pi * req.message_freq * t)
    carrier = np.cos(2 * np.pi * req.carrier_freq * t)
    signal = (1 + req.modulation_index * message) * carrier
    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "message": message.tolist(),
        "carrier": carrier.tolist(),
    }


@router.post("/fm")
def generate_fm(req: SignalRequest):
    t = np.linspace(0, req.duration, int(req.sample_rate * req.duration))
    message = np.cos(2 * np.pi * req.message_freq * t)
    carrier = np.cos(2 * np.pi * req.carrier_freq * t)
    signal = np.cos(2 * np.pi * req.carrier_freq * t + req.modulation_index * np.sin(2 * np.pi * req.message_freq * t))
    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "message": message.tolist(),
        "carrier": carrier.tolist(),
    }


@router.post("/pm")
def generate_pm(req: SignalRequest):
    t = np.linspace(0, req.duration, int(req.sample_rate * req.duration))
    message = np.cos(2 * np.pi * req.message_freq * t)
    carrier = np.cos(2 * np.pi * req.carrier_freq * t)
    signal = np.cos(2 * np.pi * req.carrier_freq * t + req.modulation_index * np.cos(2 * np.pi * req.message_freq * t))
    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "message": message.tolist(),
        "carrier": carrier.tolist(),
    }


@router.get("/list")
def list_simulations():
    """Return standard tabs plus ONLY explicitly published custom modulation scripts."""
    return {
        "standard": ["am", "fm", "pm"],
        "custom": get_published_scripts("modulation"),
    }


@router.get("/custom/{script_name}/schema")
def get_custom_schema(script_name: str):
    try:
        script_path = get_script_path("modulation", script_name)
    except ValueError as exc:
        return {"error": str(exc), "schema": []}

    if not is_published("modulation", script_name):
        return {"error": f"Custom simulation '{script_name}' is not published.", "schema": []}

    info = inspect_script_metadata(SIMULATIONS_DIR, script_path, timeout=10)
    if info.get("error"):
        return {"error": f"Failed to extract schema: {info['error']}", "schema": []}
    return {"schema": info["schema"]}


@router.post("/custom/{script_name}")
def generate_custom_by_name(script_name: str, req: dict):
    try:
        script_path = get_script_path("modulation", script_name)
    except ValueError as exc:
        return {"error": str(exc)}

    if not is_published("modulation", script_name):
        return {"error": f"Custom simulation '{script_name}' is not published."}

    return execute_script_function(SIMULATIONS_DIR, script_path, req, timeout=10)
