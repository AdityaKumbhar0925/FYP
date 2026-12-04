"""Role-based authentication, signed tokens, and public-production controls."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Callable, Dict, Optional

from fastapi import Header, HTTPException

from core.users import VALID_ROLES, get_user_by_username

_PROCESS_SECRET = os.getenv("ADMIN_TOKEN_SECRET") or secrets.token_hex(32)
_TOKEN_TTL_SECONDS = 8 * 3600

_TRUTHY = {"1", "true", "yes", "on"}
_FALSY = {"0", "false", "no", "off"}
STUDIO_ROLES = ("instructor", "admin")


def is_admin_enabled() -> bool:
    """
    Determine whether privileged Studio/Admin features are enabled.

    Priority:
    1. Explicit `ENABLE_ADMIN` env var (`true`/`false`).
    2. Auto-disable when common public-production env vars are detected
       (`APP_ENV=production`, `ENVIRONMENT=production`, `NODE_ENV=production`,
       `RENDER`, `RAILWAY_ENVIRONMENT`, `FLY_APP_NAME`, `HEROKU_APP_NAME`).
    3. Default to enabled for local development.
    """
    raw = os.getenv("ENABLE_ADMIN")
    if raw is not None and raw.strip() != "":
        val = raw.strip().lower()
        if val in _FALSY:
            return False
        if val in _TRUTHY:
            return True

    env_name = (
        os.getenv("APP_ENV")
        or os.getenv("ENVIRONMENT")
        or os.getenv("NODE_ENV")
        or ""
    ).strip().lower()
    if env_name in {"prod", "production"}:
        return False

    if any(
        os.getenv(flag)
        for flag in ("RENDER", "RAILWAY_ENVIRONMENT", "FLY_APP_NAME", "HEROKU_APP_NAME")
    ):
        return False

    return True


def create_access_token(username: str, role: str, ttl_seconds: int = _TOKEN_TTL_SECONDS) -> str:
    """Create a signed HMAC-SHA256 bearer token containing subject and role."""
    payload = {
        "sub": username,
        "role": role,
        "exp": int(time.time()) + ttl_seconds,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii").rstrip("=")
    sig = hmac.new(
        _PROCESS_SECRET.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{payload_b64}.{sig_b64}"


def create_admin_token(username: str, ttl_seconds: int = _TOKEN_TTL_SECONDS) -> str:
    """Backward-compatible helper creating an admin-role token."""
    return create_access_token(username, "admin", ttl_seconds=ttl_seconds)


def verify_access_token(token: str) -> Optional[Dict[str, str]]:
    """Validate token signature, expiration, and current user record."""
    if not token or "." not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            _PROCESS_SECRET.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(sig_b64, expected_b64):
            return None

        padding = "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None

        username = payload.get("sub")
        role = payload.get("role")
        if not username or role not in VALID_ROLES:
            return None

        # Always reflect current DB role/existence so role revocations take effect immediately
        user = get_user_by_username(str(username))
        if not user:
            return None
        return {"username": user["username"], "role": user["role"]}
    except Exception:
        return None


def require_admin_enabled() -> None:
    """Block privileged Admin/Studio endpoints when disabled in public production."""
    if not is_admin_enabled():
        raise HTTPException(
            status_code=403,
            detail="Admin and Instructor features are disabled in public production.",
        )


def require_roles(*allowed_roles: str, studio_endpoint: bool = True) -> Callable:
    """Build a FastAPI dependency enforcing authentication and role membership."""

    def _dependency(authorization: Optional[str] = Header(default=None)) -> Dict[str, str]:
        if studio_endpoint:
            require_admin_enabled()

        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authentication required.")

        token = authorization[len("Bearer "):].strip()
        user = verify_access_token(token)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid or expired session.")

        if studio_endpoint and user["role"] in STUDIO_ROLES and not is_admin_enabled():
            raise HTTPException(
                status_code=403,
                detail="Admin and Instructor features are disabled in public production.",
            )

        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied for role '{user['role']}'. Required: {', '.join(allowed_roles)}.",
            )
        return user

    return _dependency


require_admin = require_roles("admin", studio_endpoint=True)
require_studio = require_roles("instructor", "admin", studio_endpoint=True)
require_authenticated = require_roles("student", "instructor", "admin", studio_endpoint=False)
