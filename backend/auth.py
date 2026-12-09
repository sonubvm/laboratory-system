"""Authentication & user session helpers (PBKDF2 password hashing + DB session tokens)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from fastapi import Header, HTTPException, Query

from backend.database import db_session
from backend.logic import now_iso


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, hex_digest = stored.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), hex_digest)


def create_session_token(user_id: int, days: int = 30) -> str:
    token = secrets.token_urlsafe(32)
    now = now_iso()
    exp = (datetime.now() + timedelta(days=days)).isoformat(timespec="seconds")
    with db_session() as conn:
        conn.execute(
            "INSERT INTO user_sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (token, user_id, exp, now),
        )
    return token


def revoke_session_token(token: str) -> None:
    with db_session() as conn:
        conn.execute("DELETE FROM user_sessions WHERE token = ?", (token,))


def resolve_user_from_token(token: str) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    with db_session() as conn:
        row = conn.fetchone(
            """
            SELECT u.id, u.username, u.email, u.full_name, u.lab_name, u.role, u.owner_user_id, u.is_active, s.expires_at
            FROM user_sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND u.is_active = 1
            """,
            (token,),
        )
        if not row:
            return None
        if row["expires_at"] < now_iso():
            conn.execute("DELETE FROM user_sessions WHERE token = ?", (token,))
            return None
        row["workspace_id"] = int(row["owner_user_id"]) if row.get("owner_user_id") else int(row["id"])
        return row


def get_current_user(
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None),
) -> Dict[str, Any]:
    raw_token = ""
    if authorization and authorization.lower().startswith("bearer "):
        raw_token = authorization.split(" ", 1)[1].strip()
    elif token:
        raw_token = token.strip()

    user = resolve_user_from_token(raw_token)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    return user
