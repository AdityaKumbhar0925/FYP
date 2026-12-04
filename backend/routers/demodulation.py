from concurrent.futures import ThreadPoolExecutor
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, Optional

from core.paths import DEMODULATIONS_DIR, get_script_path
from core.registry import get_published_scripts, is_published
from core.runner import execute_script_function, inspect_script_metadata

router = APIRouter()
logger = logging.getLogger(__name__)


class DemodulateRequest(BaseModel):
    params: Dict[str, Any] = {}
    seed: int = 42


def _build_scheme_entry(script_name: str) -> Optional[Dict[str, Any]]:
    try:
        script_path = get_script_path("demodulation", script_name)
    except ValueError:
        return None

    info = inspect_script_metadata(DEMODULATIONS_DIR, script_path, timeout=10)
    if not info or info.get("error"):
        logger.warning(
            "Skipping demodulation script '%s': %s",
            script_name,
            (info or {}).get("error", "unknown metadata error"),
        )
        return None

    meta = info.get("meta") or {}
    try:
        order = int(meta.get("order", 999))
    except (TypeError, ValueError):
        order = 999

    return {
        "id": script_name,
        "order": order,
        "name": meta.get("name") or script_name.replace("_", " ").upper(),
        "full_name": meta.get("full_name") or f"{script_name.replace('_', ' ').title()} Demodulation",
        "category": meta.get("category") or "Custom",
        "description": meta.get("description") or "Custom step-by-step demodulation pipeline.",
        "schema": info.get("schema") or [],
    }


@router.get("/schemes")
def list_demod_schemes():
    """Return ONLY explicitly published demodulation schemes from backend/demodulations/."""
    published_names = get_published_scripts("demodulation")
    if not published_names:
        return {"schemes": []}

    with ThreadPoolExecutor(max_workers=min(len(published_names), 4)) as pool:
        results = list(pool.map(_build_scheme_entry, published_names))

    schemes = [item for item in results if item is not None]
    schemes.sort(key=lambda s: (s.get("order", 999), s["id"]))
    return {"schemes": schemes}


@router.post("/{scheme}")
def run_demodulation(scheme: str, req: DemodulateRequest):
    """Execute an explicitly published demodulation script in an isolated subprocess."""
    try:
        script_path = get_script_path("demodulation", scheme)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not is_published("demodulation", scheme):
        raise HTTPException(status_code=404, detail=f"Demodulation scheme '{scheme}' is not published.")

    exec_params = dict(req.params)
    exec_params["seed"] = req.seed
    return execute_script_function(DEMODULATIONS_DIR, script_path, exec_params, timeout=10)
