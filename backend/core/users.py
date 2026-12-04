"""SQLite-backed user store and PBKDF2 password hashing for RBAC."""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import threading
from typing import Dict, List, Optional

from core.paths import BACKEND_DIR

USERS_DB_PATH = os.path.join(BACKEND_DIR, "users.db")
VALID_ROLES = ("student", "instructor", "admin")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
_DB_LOCK = threading.RLock()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(USERS_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _hash_password(password: str, salt: Optional[bytes] = None) -> str:
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000).hex()
        return hmac.compare_digest(expected, digest_hex)
    except Exception:
        return False


def validate_username(username: str) -> str:
    cleaned = (username or "").strip()
    if not _USERNAME_RE.match(cleaned):
        raise ValueError("Username must be 3-32 characters (letters, digits, '_', '.', '-').")
    return cleaned


def validate_role(role: str) -> str:
    cleaned = (role or "").strip().lower()
    if cleaned not in VALID_ROLES:
        raise ValueError(f"Invalid role '{role}'. Expected one of: {', '.join(VALID_ROLES)}.")
    return cleaned


def init_users_db() -> None:
    """Create the users table and seed default RBAC accounts if empty."""
    with _DB_LOCK:
        os.makedirs(os.path.dirname(USERS_DB_PATH), exist_ok=True)
        with _connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('student', 'instructor', 'admin')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if count == 0:
                admin_user = os.getenv("ADMIN_USERNAME", "admin")
                admin_pass = os.getenv("ADMIN_PASSWORD", "adityakumbhar")
                inst_pass = os.getenv("INSTRUCTOR_PASSWORD", "instructor")
                stud_pass = os.getenv("STUDENT_PASSWORD", "student")

                seeds = [
                    (admin_user, _hash_password(admin_pass), "admin"),
                    ("instructor", _hash_password(inst_pass), "instructor"),
                    ("student", _hash_password(stud_pass), "student"),
                ]
                for uname, phash, role in seeds:
                    conn.execute(
                        "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                        (uname, phash, role),
                    )
            conn.commit()


def authenticate_user(username: str, password: str) -> Optional[Dict[str, str]]:
    """Verify credentials and return {username, role} or None."""
    init_users_db()
    uname = (username or "").strip()
    if not uname or not password:
        return None
    with _DB_LOCK, _connect() as conn:
        row = conn.execute(
            "SELECT username, password_hash, role FROM users WHERE username = ?",
            (uname,),
        ).fetchone()
    if not row or not _verify_password(password, row["password_hash"]):
        return None
    return {"username": row["username"], "role": row["role"]}


def get_user_by_username(username: str) -> Optional[Dict[str, str]]:
    """Fetch a user's public metadata by username."""
    init_users_db()
    with _DB_LOCK, _connect() as conn:
        row = conn.execute(
            "SELECT username, role, created_at FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    if not row:
        return None
    return {"username": row["username"], "role": row["role"], "created_at": row["created_at"]}


def list_users() -> List[Dict[str, str]]:
    """Return all users without password hashes."""
    init_users_db()
    with _DB_LOCK, _connect() as conn:
        rows = conn.execute(
            "SELECT username, role, created_at FROM users ORDER BY CASE role WHEN 'admin' THEN 1 WHEN 'instructor' THEN 2 ELSE 3 END, username"
        ).fetchall()
    return [
        {"username": r["username"], "role": r["role"], "created_at": r["created_at"]}
        for r in rows
    ]


def create_user(username: str, password: str, role: str) -> Dict[str, str]:
    """Create a new user with a hashed password and validated role."""
    init_users_db()
    uname = validate_username(username)
    valid_role = validate_role(role)
    if not password or len(password) < 4:
        raise ValueError("Password must be at least 4 characters long.")

    phash = _hash_password(password)
    with _DB_LOCK, _connect() as conn:
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (uname, phash, valid_role),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"Username '{uname}' already exists.") from exc
    return get_user_by_username(uname)  # type: ignore[return-value]


def update_user_role(username: str, role: str) -> Dict[str, str]:
    """Change a user's role while protecting the last remaining admin."""
    init_users_db()
    uname = validate_username(username)
    new_role = validate_role(role)
    with _DB_LOCK, _connect() as conn:
        row = conn.execute("SELECT role FROM users WHERE username = ?", (uname,)).fetchone()
        if not row:
            raise LookupError(f"User '{uname}' not found.")
        if row["role"] == "admin" and new_role != "admin":
            admin_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]
            if admin_count <= 1:
                raise ValueError("Cannot demote the last remaining admin account.")
        conn.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, uname))
        conn.commit()
    return get_user_by_username(uname)  # type: ignore[return-value]


def delete_user(username: str) -> None:
    """Delete a user while protecting the last remaining admin."""
    init_users_db()
    uname = validate_username(username)
    with _DB_LOCK, _connect() as conn:
        row = conn.execute("SELECT role FROM users WHERE username = ?", (uname,)).fetchone()
        if not row:
            raise LookupError(f"User '{uname}' not found.")
        if row["role"] == "admin":
            admin_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]
            if admin_count <= 1:
                raise ValueError("Cannot delete the last remaining admin account.")
        conn.execute("DELETE FROM users WHERE username = ?", (uname,))
        conn.commit()
