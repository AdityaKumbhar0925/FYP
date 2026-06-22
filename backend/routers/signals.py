from fastapi import APIRouter
from pydantic import BaseModel
import numpy as np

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
    # AM Equation: s(t) = [1 + m * cos(2 * pi * fm * t)] * cos(2 * pi * fc * t)
    # where m is the modulation index
    message = np.cos(2 * np.pi * req.message_freq * t)
    carrier = np.cos(2 * np.pi * req.carrier_freq * t)
    signal = (1 + req.modulation_index * message) * carrier
    
    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "message": message.tolist(),
        "carrier": carrier.tolist()
    }

@router.post("/fm")
def generate_fm(req: SignalRequest):
    t = np.linspace(0, req.duration, int(req.sample_rate * req.duration))
    # FM Equation: s(t) = cos(2 * pi * fc * t + m * sin(2 * pi * fm * t))
    # For a simple tone modulation
    message = np.cos(2 * np.pi * req.message_freq * t)
    carrier = np.cos(2 * np.pi * req.carrier_freq * t)
    signal = np.cos(2 * np.pi * req.carrier_freq * t + req.modulation_index * np.sin(2 * np.pi * req.message_freq * t))
    
    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "message": message.tolist(),
        "carrier": carrier.tolist()
    }

@router.post("/pm")
def generate_pm(req: SignalRequest):
    t = np.linspace(0, req.duration, int(req.sample_rate * req.duration))
    # PM Equation: s(t) = cos(2 * pi * fc * t + m * cos(2 * pi * fm * t))
    message = np.cos(2 * np.pi * req.message_freq * t)
    carrier = np.cos(2 * np.pi * req.carrier_freq * t)
    signal = np.cos(2 * np.pi * req.carrier_freq * t + req.modulation_index * np.cos(2 * np.pi * req.message_freq * t))
    
    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "message": message.tolist(),
        "carrier": carrier.tolist()
    }

import subprocess
import os
import json

# Resolve the backend root directory relative to this file's location
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMULATIONS_DIR = os.path.join(BASE_DIR, "simulations")
@router.get("/list")
def list_simulations():
    standard_sims = ["am", "fm", "pm"]
    custom_sims = []
    
    simulations_dir = SIMULATIONS_DIR
    if os.path.exists(simulations_dir):
        for f in os.listdir(simulations_dir):
            if f.endswith(".py") and f != "__init__.py":
                # Remove the .py extension for the frontend
                custom_sims.append(f[:-3])
                
    return {
        "standard": standard_sims,
        "custom": custom_sims
    }

def get_script_path(script_name: str):
    if not script_name.isalnum() and "_" not in script_name:
        raise ValueError("Invalid script name format.")
    simulations_dir = SIMULATIONS_DIR
    return os.path.join(simulations_dir, f"{script_name}.py")

@router.get("/custom/{script_name}/schema")
def get_custom_schema(script_name: str):
    try:
        script_path = get_script_path(script_name)
    except ValueError as e:
        return {"error": str(e), "schema": []}
        
    if not os.path.exists(script_path):
        return {"error": f"Custom simulation '{script_name}' not found.", "schema": []}
        
    try:
        simulations_dir = SIMULATIONS_DIR
        cmd = ["python", "-c", f"import sys, json, os; sys.path.insert(0, r'{simulations_dir}'); import {script_name}; print(json.dumps({script_name}.get_schema()))"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        
        if result.returncode != 0:
            return {"error": "Failed to extract schema: " + result.stderr, "schema": []}
            
        schema_data = json.loads(result.stdout)
        return {"schema": schema_data}
    except Exception as e:
        return {"error": str(e), "schema": []}

@router.post("/custom/{script_name}")
def generate_custom_by_name(script_name: str, req: dict):
    try:
        script_path = get_script_path(script_name)
    except ValueError as e:
        return {"error": str(e)}
        
    if not os.path.exists(script_path):
        return {"error": f"Custom simulation '{script_name}' not found."}
        
    try:
        req_json = json.dumps(req)
        simulations_dir = SIMULATIONS_DIR
        cmd = ["python", "-c", f"import sys, json, os; sys.path.insert(0, r'{simulations_dir}'); import {script_name}; print(json.dumps({script_name}.execute(json.loads(sys.argv[1]))))", req_json]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if result.returncode != 0:
            err_line = [line for line in result.stderr.strip().split('\n') if line.strip()][-1] if result.stderr.strip() else "Unknown Execution Error"
            return {"error": f"Script Execution Exception: {err_line}"}
            
        # Optional: handling strict json payload replacements
        stdout_safe = result.stdout.replace("NaN", "null").replace("Infinity", "null").replace("-Infinity", "null")
        output_data = json.loads(stdout_safe)
        return output_data
    except json.JSONDecodeError:
        return {"error": "Custom script ran but did not return a valid standard JSON structure. Verify no stray 'print()' statements exist."}
    except subprocess.TimeoutExpired:
        return {"error": "Custom simulation took too long to run (timed out)."}
    except Exception as e:
        return {"error": str(e)}
