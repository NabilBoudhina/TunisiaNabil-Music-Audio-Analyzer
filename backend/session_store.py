"""SQLite persistence helpers for TNMAA browser sessions.

This module is deliberately not wired into FastAPI routes or app startup.
Callers must provide a connection with the v1.7.0 identity schema applied.
Only token digests are stored; the raw token is returned once to the caller.
"""
from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.session_security import (
    DEFAULT_SESSION_TTL_SECONDS,
    hash_session_token,
    generate_session_token,
)


class SessionStoreError(ValueError):
    """Raised when session persistence inputs are invalid."""


def _utc(value: datetime | None) -> datetime:
    result = value or datetime.now(timezone.utc)
    if not isinstance(result, datetime) or result.tzinfo is None:
        raise SessionStoreError("Session timestamps must be timezone-aware")
    return result.astimezone(timezone.utc)


def _stamp(value: datetime) -> str:
    return value.isoformat()


def create_session(
    connection: sqlite3.Connection,
    user_id: str,
    *,
    now: datetime | None = None,
    ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS,
) -> dict[str, str]:
    """Create a session for an active user; return raw token exactly once."""
    if not isinstance(user_id, str) or not user_id.strip():
        raise SessionStoreError("user_id is required")
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise SessionStoreError("ttl_seconds must be a positive integer")
    created = _utc(now)
    expires = created + timedelta(seconds=ttl_seconds)
    user = connection.execute(
        "SELECT status FROM users WHERE id=?", (user_id,)
    ).fetchone()
    if user is None or user[0] != "active":
        raise SessionStoreError("An active user is required")

    token = generate_session_token()
    session_id = secrets.token_urlsafe(18)
    connection.execute(
        """INSERT INTO user_sessions
           (id, user_id, session_token_hash, created_at, expires_at, revoked_at, last_seen_at)
           VALUES (?, ?, ?, ?, ?, NULL, ?)""",
        (session_id, user_id, hash_session_token(token), _stamp(created), _stamp(expires), _stamp(created)),
    )
    return {"session_id": session_id, "token": token, "expires_at": _stamp(expires)}


def get_active_session(
    connection: sqlite3.Connection,
    token: str,
    *,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    """Resolve a valid session and active user; return no raw token or hash."""
    current = _stamp(_utc(now))
    try:
        digest = hash_session_token(token)
    except (TypeError, ValueError):
        return None
    row = connection.execute(
        """SELECT s.id, s.user_id, s.expires_at, u.email, u.display_name, u.status
           FROM user_sessions AS s
           JOIN users AS u ON u.id=s.user_id
           WHERE s.session_token_hash=? AND s.revoked_at IS NULL
             AND s.expires_at > ? AND u.status='active'""",
        (digest, current),
    ).fetchone()
    if row is None:
        return None
    connection.execute(
        "UPDATE user_sessions SET last_seen_at=? WHERE id=?",
        (current, row[0]),
    )
    return {
        "session_id": row[0],
        "user_id": row[1],
        "expires_at": row[2],
        "email": row[3],
        "display_name": row[4],
    }


def revoke_session(
    connection: sqlite3.Connection,
    token: str,
    *,
    now: datetime | None = None,
) -> bool:
    """Revoke the matching active session; repeated/unknown revocation is false."""
    try:
        digest = hash_session_token(token)
    except (TypeError, ValueError):
        return False
    cursor = connection.execute(
        """UPDATE user_sessions SET revoked_at=?
           WHERE session_token_hash=? AND revoked_at IS NULL""",
        (_stamp(_utc(now)), digest),
    )
    return cursor.rowcount == 1
