"""Isolated subprocess execution helpers for simulation and demodulation scripts."""

import json
import subprocess
import sys
from typing import Any, Dict, Optional


def _sanitize_json_stdout(stdout: str) -> Any:
    safe = stdout.replace("NaN", "null").replace("Infinity", "null").replace("-Infinity", "null")
    return json.loads(safe)


def inspect_script_metadata(module_dir: str, script_path: str, timeout: int = 4) -> Optional[Dict[str, Any]]:
    """Extract get_meta() and get_schema() from a script in an isolated subprocess."""
    probe_code = (
        "import importlib.util, json, sys;"
        "sys.path.insert(0, sys.argv[1]);"
        "spec = importlib.util.spec_from_file_location('plugin_mod', sys.argv[2]);"
        "mod = importlib.util.module_from_spec(spec);"
        "spec.loader.exec_module(mod);"
        "meta = mod.get_meta() if hasattr(mod, 'get_meta') else {};"
        "schema = mod.get_schema() if hasattr(mod, 'get_schema') else [];"
        "print(json.dumps({'meta': meta, 'schema': schema}))"
    )
    try:
        res = subprocess.run(
            [sys.executable, "-c", probe_code, module_dir, script_path],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return {"error": res.stderr.strip() or "Failed to load metadata/schema", "meta": {}, "schema": []}
        data = json.loads(res.stdout.strip())
        return {"meta": data.get("meta") or {}, "schema": data.get("schema") or []}
    except Exception as exc:
        return {"error": str(exc), "meta": {}, "schema": []}


def execute_script_function(
    module_dir: str,
    script_path: str,
    params: Dict[str, Any],
    timeout: int = 10,
) -> Dict[str, Any]:
    """Run mod.execute(params) inside an isolated subprocess and return parsed JSON."""
    runner_code = (
        "import importlib.util, json, sys;"
        "sys.path.insert(0, sys.argv[1]);"
        "spec = importlib.util.spec_from_file_location('plugin_mod', sys.argv[2]);"
        "mod = importlib.util.module_from_spec(spec);"
        "spec.loader.exec_module(mod);"
        "print(json.dumps(mod.execute(json.loads(sys.argv[3]))))"
    )
    try:
        res = subprocess.run(
            [sys.executable, "-c", runner_code, module_dir, script_path, json.dumps(params)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if res.returncode != 0:
            err_lines = [ln for ln in res.stderr.strip().splitlines() if ln.strip()]
            err_line = err_lines[-1] if err_lines else "Unknown Execution Error"
            return {"error": f"Script Execution Exception: {err_line}"}
        return _sanitize_json_stdout(res.stdout)
    except json.JSONDecodeError:
        return {"error": "Script did not return valid JSON. Verify no stray print() statements exist."}
    except subprocess.TimeoutExpired:
        return {"error": f"Script timed out after {timeout} seconds."}
    except Exception as exc:
        return {"error": str(exc)}


def run_admin_test_script(
    module_dir: str,
    script_path: str,
    params_json: str = "{}",
    timeout: int = 10,
) -> Dict[str, Any]:
    """Execute an uploaded/edited script for Admin preview (supports execute() or __main__)."""
    runner_code = (
        "import importlib.util, json, runpy, sys;"
        "sys.path.insert(0, sys.argv[1]);"
        "spec = importlib.util.spec_from_file_location('admin_test_mod', sys.argv[2]);"
        "mod = importlib.util.module_from_spec(spec);"
        "spec.loader.exec_module(mod);"
        "has_exec = hasattr(mod, 'execute');"
        "print(json.dumps(mod.execute(json.loads(sys.argv[3])))) if has_exec else runpy.run_path(sys.argv[2], run_name='__main__')"
    )
    try:
        res = subprocess.run(
            [sys.executable, "-c", runner_code, module_dir, script_path, params_json],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "stdout": res.stdout,
            "stderr": res.stderr,
            "return_code": res.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"error": f"Script execution timed out after {timeout} seconds."}
    except Exception as exc:
        return {"error": str(exc)}
