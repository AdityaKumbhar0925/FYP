"""Explicit publication registry controlling which scripts are visible to students."""

import json
import os
import threading
from typing import Dict, List

from core.paths import REGISTRY_FILE, list_folder_scripts, normalize_category, validate_script_name

_REGISTRY_LOCK = threading.RLock()


def _empty_registry() -> Dict[str, List[str]]:
    return {"modulation": [], "demodulation": []}


def _load_registry_unlocked() -> Dict[str, List[str]]:
    if not os.path.exists(REGISTRY_FILE):
        return _empty_registry()
    try:
        with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {
            "modulation": sorted(set(data.get("modulation", []))),
            "demodulation": sorted(set(data.get("demodulation", []))),
        }
    except (json.JSONDecodeError, OSError):
        return _empty_registry()


def load_registry() -> Dict[str, List[str]]:
    """Load the published script registry from disk."""
    with _REGISTRY_LOCK:
        return _load_registry_unlocked()


def _save_registry_unlocked(registry: Dict[str, List[str]]) -> None:
    os.makedirs(os.path.dirname(REGISTRY_FILE), exist_ok=True)
    tmp_path = f"{REGISTRY_FILE}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)
    os.replace(tmp_path, REGISTRY_FILE)


def get_published_scripts(category: str) -> List[str]:
    """Return script names that are both explicitly published AND present on disk."""
    cat = normalize_category(category)
    registry = load_registry()
    on_disk = set(list_folder_scripts(cat))
    return sorted(name for name in registry.get(cat, []) if name in on_disk)


def is_published(category: str, script_name: str) -> bool:
    """Check whether a script is explicitly published and exists in its folder."""
    cat = normalize_category(category)
    validate_script_name(script_name)
    return script_name in get_published_scripts(cat)


def mark_published(category: str, script_name: str) -> List[str]:
    """Add a script to the published registry."""
    cat = normalize_category(category)
    validate_script_name(script_name)
    with _REGISTRY_LOCK:
        registry = _load_registry_unlocked()
        items = set(registry.get(cat, []))
        items.add(script_name)
        registry[cat] = sorted(items)
        _save_registry_unlocked(registry)
        return registry[cat]


def mark_unpublished(category: str, script_name: str) -> List[str]:
    """Remove a script from the published registry without deleting its source file."""
    cat = normalize_category(category)
    validate_script_name(script_name)
    with _REGISTRY_LOCK:
        registry = _load_registry_unlocked()
        items = set(registry.get(cat, []))
        items.discard(script_name)
        registry[cat] = sorted(items)
        _save_registry_unlocked(registry)
        return registry[cat]


def list_admin_scripts(category: str) -> List[Dict[str, object]]:
    """List all scripts in a folder along with their published status."""
    cat = normalize_category(category)
    published_set = set(get_published_scripts(cat))
    return [
        {"name": name, "published": name in published_set}
        for name in list_folder_scripts(cat)
    ]
