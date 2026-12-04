"""Admin authentication and public-production disable controls."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Header, HTTPException

_PROCESS_SECRET = os.getenv("ADMIN_TOKEN_SECRET") or secrets.token_hex(32)
_TOKEN_TTL_SECONDS = 8 * 3600

_TRUTHY = {"1", "true", "yes", "on"}
_FALSY = {"0", "false", "no", "off"}


def is_admin_enabled() -> bool:
    """
    Determine whether Admin login & endpoints are enabled.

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


def verify_credentials(username: str, password: str) -> bool:
    """Verify username and password using constant-time comparison."""
    expected_user = os.getenv("ADMIN_USERNAME", "admin")
    expected_pass = os.getenv("ADMIN_PASSWORD", "admin")
    user_ok = secrets.compare_digest(username.encode("utf-8"), expected_user.encode("utf-8"))
    pass_ok = secrets.compare_digest(password.encode("utf-8"), expected_pass.encode("utf-8"))
    return user_ok and pass_ok


def create_admin_token(username: str, ttl_seconds: int = _TOKEN_TTL_SECONDS) -> str:
    """Create a signed HMAC-SHA256 bearer token."""
    payload = {
        "sub": username,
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


def verify_admin_token(token: str) -> Optional[dict]:
    """Validate token signature and expiration; return payload or None."""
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
        return payload
    except Exception:
        return None


def require_admin_enabled() -> None:
    """Block all Admin endpoints when disabled in public production."""
    if not is_admin_enabled():
        raise HTTPException(
            status_code=403,
            detail="Admin features are disabled in public production.",
        )


def require_admin(authorization: Optional[str] = Header(default=None)) -> str:
    """Ensure Admin is enabled and the caller holds a valid Bearer token."""
    require_admin_enabled()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Admin authentication required.")
    token = authorization[len("Bearer "):].strip()
    payload = verify_admin_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="Invalid or expired admin session.")
    return str(payload["sub"])
