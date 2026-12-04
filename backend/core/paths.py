"""Canonical filesystem paths and script name validation."""

import os
import re

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMULATIONS_DIR = os.path.join(BACKEND_DIR, "simulations")
DEMODULATIONS_DIR = os.path.join(BACKEND_DIR, "demodulations")
TEMPLATES_DIR = os.path.join(BACKEND_DIR, "templates")
REGISTRY_FILE = os.path.join(BACKEND_DIR, "published_registry.json")

VALID_CATEGORIES = ("modulation", "demodulation")
_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def normalize_category(category: str) -> str:
    """Validate and return canonical category ('modulation' or 'demodulation')."""
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Invalid category '{category}'. Expected 'modulation' or 'demodulation'.")
    return category


def get_category_dir(category: str) -> str:
    """Return the folder storing scripts for the given category."""
    cat = normalize_category(category)
    return DEMODULATIONS_DIR if cat == "demodulation" else SIMULATIONS_DIR


def validate_script_name(script_name: str) -> str:
    """Ensure script_name is a safe Python module stem (no path traversal or _ prefix)."""
    if not script_name or not _SAFE_NAME_RE.match(script_name) or script_name.startswith("_"):
        raise ValueError(
            "Script name must start with a letter or digit and contain only letters, digits, '_' or '-'."
        )
    return script_name


def validate_filename(filename: str) -> str:
    """Validate an uploaded .py filename and return the sanitized basename."""
    base = os.path.basename(filename or "")
    if not base.endswith(".py"):
        raise ValueError("Only .py files are allowed.")
    validate_script_name(base[:-3])
    return base


def get_script_path(category: str, script_name: str) -> str:
    """Resolve the absolute path to a script inside its category folder."""
    validate_script_name(script_name)
    return os.path.join(get_category_dir(category), f"{script_name}.py")


def list_folder_scripts(category: str) -> list[str]:
    """List all non-internal .py script stems currently present in the category folder."""
    target_dir = get_category_dir(category)
    if not os.path.exists(target_dir):
        return []
    return sorted(
        fname[:-3]
        for fname in os.listdir(target_dir)
        if fname.endswith(".py") and not fname.startswith("_")
    )
