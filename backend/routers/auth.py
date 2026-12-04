"""Authentication and Role-Based Access Control (RBAC) endpoints."""

from typing import Dict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core.auth import (
    STUDIO_ROLES,
    create_access_token,
    is_admin_enabled,
    require_admin,
    require_authenticated,
)
from core.users import (
    VALID_ROLES,
    authenticate_user,
    create_user,
    delete_user,
    list_users,
    update_user_role,
)

router = APIRouter()


class CredentialsRequest(BaseModel):
    username: str
    password: str


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "student"


class UpdateRoleRequest(BaseModel):
    role: str


@router.get("/status")
async def auth_status():
    """Return deployment auth configuration."""
    return {
        "admin_enabled": is_admin_enabled(),
        "roles": list(VALID_ROLES),
    }


@router.post("/login")
async def login(req: CredentialsRequest):
    """Authenticate any user (student, instructor, or admin) and issue a role-scoped token."""
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    if user["role"] in STUDIO_ROLES and not is_admin_enabled():
        raise HTTPException(
            status_code=403,
            detail="Admin and Instructor login is disabled in public production.",
        )

    token = create_access_token(user["username"], user["role"])
    return {
        "token": token,
        "username": user["username"],
        "role": user["role"],
        "expires_in": 28800,
    }


@router.post("/register")
async def register_student(req: CredentialsRequest):
    """Self-registration endpoint (strictly assigns the 'student' role)."""
    try:
        user = create_user(req.username, req.password, "student")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    token = create_access_token(user["username"], user["role"])
    return {
        "token": token,
        "username": user["username"],
        "role": user["role"],
        "expires_in": 28800,
    }


@router.get("/me")
async def get_me(current_user: Dict[str, str] = Depends(require_authenticated)):
    """Verify current session token and return active username + role."""
    if current_user["role"] in STUDIO_ROLES and not is_admin_enabled():
        raise HTTPException(
            status_code=403,
            detail="Admin and Instructor sessions are disabled in public production.",
        )
    return {
        "authenticated": True,
        "username": current_user["username"],
        "role": current_user["role"],
    }


@router.get("/users")
async def admin_list_users(_admin: Dict[str, str] = Depends(require_admin)):
    """List all users and their roles (Admin only)."""
    return {"users": list_users()}


@router.post("/users")
async def admin_create_user(
    req: CreateUserRequest,
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Create a user with any role (Admin only)."""
    try:
        user = create_user(req.username, req.password, req.role)
        return {"success": True, "user": user}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/users/{username}/role")
async def admin_update_role(
    username: str,
    req: UpdateRoleRequest,
    admin_user: Dict[str, str] = Depends(require_admin),
):
    """Update a user's role (Admin only)."""
    if username == admin_user["username"] and req.role.strip().lower() != "admin":
        raise HTTPException(status_code=400, detail="You cannot demote your own active admin account.")
    try:
        updated = update_user_role(username, req.role)
        return {"success": True, "user": updated}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/users/{username}")
async def admin_delete_user(
    username: str,
    admin_user: Dict[str, str] = Depends(require_admin),
):
    """Delete a user account (Admin only)."""
    if username == admin_user["username"]:
        raise HTTPException(status_code=400, detail="You cannot delete your own active admin account.")
    try:
        delete_user(username)
        return {"success": True, "message": f"Deleted user '{username}'."}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
