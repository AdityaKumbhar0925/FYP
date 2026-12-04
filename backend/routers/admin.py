from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel
import os
import tempfile
import uuid
from typing import Dict

from core.auth import (
    STUDIO_ROLES,
    create_access_token,
    is_admin_enabled,
    require_admin,
    require_admin_enabled,
    require_studio,
)
from core.users import authenticate_user
from core.paths import (
    TEMPLATES_DIR,
    get_category_dir,
    get_script_path,
    normalize_category,
    validate_filename,
    validate_script_name,
)
from core.registry import list_admin_scripts, mark_published, mark_unpublished
from core.runner import run_admin_test_script

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


@router.get("/status")
async def admin_status():
    """Public check indicating whether Studio/Admin mode is enabled on this deployment."""
    return {"admin_enabled": is_admin_enabled()}


@router.post("/login")
async def admin_login(req: LoginRequest, _: None = Depends(require_admin_enabled)):
    """Authenticate an instructor or admin for Studio access."""
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    if user["role"] not in STUDIO_ROLES:
        raise HTTPException(status_code=403, detail="Student accounts cannot access Admin Studio.")
    token = create_access_token(user["username"], user["role"])
    return {"token": token, "username": user["username"], "role": user["role"], "expires_in": 28800}


@router.get("/me")
async def admin_me(studio_user: Dict[str, str] = Depends(require_studio)):
    """Verify that the caller's Studio/Admin token is still valid."""
    return {
        "authenticated": True,
        "username": studio_user["username"],
        "role": studio_user["role"],
    }


@router.get("/list")
async def list_scripts(
    category: str = Query("modulation"),
    _user: Dict[str, str] = Depends(require_studio),
):
    """List all scripts (both Draft and Published) in the requested category folder."""
    try:
        cat = normalize_category(category)
    except ValueError as exc:
        return {"error": str(exc), "scripts": []}
    return {"category": cat, "scripts": list_admin_scripts(cat)}


@router.get("/template")
async def get_template(
    category: str = Query("modulation"),
    _user: Dict[str, str] = Depends(require_studio),
):
    """Return the starter template code for modulation or demodulation."""
    try:
        cat = normalize_category(category)
    except ValueError as exc:
        return {"error": str(exc)}

    template_file = "demodulation_template.py" if cat == "demodulation" else "modulation_template.py"
    template_path = os.path.join(TEMPLATES_DIR, template_file)
    if not os.path.exists(template_path):
        return {"error": f"Template '{template_file}' not found."}

    with open(template_path, "r", encoding="utf-8") as f:
        return {
            "success": True,
            "filename": "my_demodulation.py" if cat == "demodulation" else "my_simulation.py",
            "code": f.read(),
        }


@router.post("/execute")
async def execute_script(
    file: UploadFile = File(...),
    params: str = Form("{}"),
    category: str = Form("modulation"),
    _user: Dict[str, str] = Depends(require_studio),
):
    """Run a script in a temporary sandbox for Admin testing without saving or publishing."""
    try:
        cat = normalize_category(category)
    except ValueError as exc:
        return {"error": str(exc)}

    if not (file.filename or "").endswith(".py"):
        return {"error": "Only .py files are allowed."}

    content = await file.read()
    target_dir = get_category_dir(cat)
    script_path = os.path.join(tempfile.gettempdir(), f"script_{uuid.uuid4()}.py")

    with open(script_path, "wb") as f:
        f.write(content)

    try:
        return run_admin_test_script(target_dir, script_path, params_json=params, timeout=10)
    finally:
        if os.path.exists(script_path):
            os.remove(script_path)


@router.post("/save-draft")
async def save_draft(
    file: UploadFile = File(...),
    category: str = Form("modulation"),
    _user: Dict[str, str] = Depends(require_studio),
):
    """Save a script to its category folder as an unpublished Draft (hidden from students)."""
    try:
        cat = normalize_category(category)
        safe_name = validate_filename(file.filename)
    except ValueError as exc:
        return {"error": str(exc)}

    content = await file.read()
    target_dir = get_category_dir(cat)
    os.makedirs(target_dir, exist_ok=True)
    script_path = os.path.join(target_dir, safe_name)

    try:
        with open(script_path, "wb") as f:
            f.write(content)
        return {
            "success": True,
            "message": f"Saved '{safe_name}' to {cat} drafts (not visible to students until published).",
        }
    except Exception as exc:
        return {"error": f"Failed to save draft: {str(exc)}"}


@router.post("/publish")
async def publish_script(
    file: UploadFile = File(...),
    category: str = Form("modulation"),
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Save a script to its category folder AND explicitly publish it to students."""
    try:
        cat = normalize_category(category)
        safe_name = validate_filename(file.filename)
    except ValueError as exc:
        return {"error": str(exc)}

    content = await file.read()
    target_dir = get_category_dir(cat)
    os.makedirs(target_dir, exist_ok=True)
    script_path = os.path.join(target_dir, safe_name)

    try:
        with open(script_path, "wb") as f:
            f.write(content)
        stem = safe_name[:-3]
        mark_published(cat, stem)
        return {
            "success": True,
            "message": f"Published '{safe_name}'! Students can now access it.",
        }
    except Exception as exc:
        return {"error": f"Failed to publish: {str(exc)}"}


@router.post("/publish-existing/{script_name}")
async def publish_existing_script(
    script_name: str,
    category: str = Query("modulation"),
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Publish a script already saved in the folder so students can access it."""
    try:
        cat = normalize_category(category)
        script_path = get_script_path(cat, script_name)
    except ValueError as exc:
        return {"error": str(exc)}

    if not os.path.exists(script_path):
        return {"error": f"Script '{script_name}.py' not found."}

    mark_published(cat, script_name)
    return {"success": True, "message": f"Published '{script_name}.py' to students!"}


@router.post("/unpublish/{script_name}")
async def unpublish_script(
    script_name: str,
    category: str = Query("modulation"),
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Hide a script from students while keeping its file in the folder as a Draft."""
    try:
        cat = normalize_category(category)
        validate_script_name(script_name)
    except ValueError as exc:
        return {"error": str(exc)}

    mark_unpublished(cat, script_name)
    return {"success": True, "message": f"Unpublished '{script_name}.py'. Kept as draft."}


@router.get("/script/{script_name}")
async def get_script(
    script_name: str,
    category: str = Query("modulation"),
    _user: Dict[str, str] = Depends(require_studio),
):
    """Read a script's source code for editing in Admin Studio."""
    try:
        cat = normalize_category(category)
        script_path = get_script_path(cat, script_name)
    except ValueError as exc:
        return {"error": str(exc)}

    if not os.path.exists(script_path):
        return {"error": f"Script '{script_name}' not found."}

    try:
        with open(script_path, "r", encoding="utf-8") as f:
            return {"success": True, "code": f.read()}
    except Exception as exc:
        return {"error": f"Failed to read script: {str(exc)}"}


@router.delete("/delete/{script_name}")
async def delete_script(
    script_name: str,
    category: str = Query("modulation"),
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Unpublish and permanently delete a script file from disk."""
    try:
        cat = normalize_category(category)
        script_path = get_script_path(cat, script_name)
    except ValueError as exc:
        return {"error": str(exc)}

    mark_unpublished(cat, script_name)
    if os.path.exists(script_path):
        try:
            os.remove(script_path)
            return {"success": True, "message": f"Script '{script_name}' deleted successfully."}
        except Exception as exc:
            return {"error": f"Failed to delete: {str(exc)}"}
    return {"error": f"Script '{script_name}' not found."}
