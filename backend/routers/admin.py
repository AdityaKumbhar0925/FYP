from fastapi import APIRouter, UploadFile, File, Form
import subprocess
import os
import tempfile
import uuid

router = APIRouter()

# Resolve the backend root directory relative to this file's location
# This file is at backend/routers/admin.py, so go up two levels to get backend/
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMULATIONS_DIR = os.path.join(BASE_DIR, "simulations")

@router.post("/execute")
async def execute_script(file: UploadFile = File(...), params: str = Form("{}")):
    if not file.filename.endswith('.py'):
        return {"error": "Only .py files are allowed."}

    content = await file.read()
    
    script_id = str(uuid.uuid4())
    temp_dir = tempfile.gettempdir()
    script_path = os.path.join(temp_dir, f"script_{script_id}.py")
    
    with open(script_path, "wb") as f:
        f.write(content)
        
    try:
        # Execute the python script, passing the params as a command line argument
        result = subprocess.run(["python", script_path, params], capture_output=True, text=True, timeout=10)
        
        output = result.stdout
        error = result.stderr
        return_code = result.returncode
        
        return {
            "stdout": output,
            "stderr": error,
            "return_code": return_code
        }
    except subprocess.TimeoutExpired:
        return {"error": "Script execution timed out after 10 seconds."}
    except Exception as e:
        return {"error": str(e)}
    finally:
        if os.path.exists(script_path):
            os.remove(script_path)

@router.post("/publish")
async def publish_script(file: UploadFile = File(...)):
    if not file.filename.endswith('.py'):
        return {"error": "Only .py files are allowed."}

    content = await file.read()
    
    simulations_dir = SIMULATIONS_DIR
    os.makedirs(simulations_dir, exist_ok=True)
    
    # Save the script into the backend simulations directory
    script_path = os.path.join(simulations_dir, file.filename)
    
    try:
        with open(script_path, "wb") as f:
            f.write(content)
        return {"success": True, "message": f"Custom simulation '{file.filename}' successfully published for all students!"}
    except Exception as e:
        return {"error": f"Failed to publish: {str(e)}"}

@router.delete("/delete/{script_name}")
async def delete_script(script_name: str):
    simulations_dir = SIMULATIONS_DIR
    script_path = os.path.join(simulations_dir, f"{script_name}.py")
    
    if os.path.exists(script_path):
        try:
            os.remove(script_path)
            return {"success": True, "message": f"Script '{script_name}' deleted successfully."}
        except Exception as e:
            return {"error": f"Failed to delete: {str(e)}"}
    else:
        return {"error": f"Script '{script_name}' not found."}

@router.get("/script/{script_name}")
async def get_script(script_name: str):
    simulations_dir = SIMULATIONS_DIR
    script_path = os.path.join(simulations_dir, f"{script_name}.py")
    
    if os.path.exists(script_path):
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                content = f.read()
            return {"success": True, "code": content}
        except Exception as e:
            return {"error": f"Failed to read script: {str(e)}"}
    else:
        return {"error": f"Script '{script_name}' not found."}
