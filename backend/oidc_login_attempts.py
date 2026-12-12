"""One-time server-side storage for Google OIDC authorization attempts.

The PKCE verifier is encrypted at rest with a dedicated Fernet key. State and
nonce are stored as SHA-256 digests. Callers must keep the encryption key in a
secret manager/environment variable, never in source control or the database.
This module does not expose HTTP routes or perform the OAuth token exchange.
"""
from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken

from backend.oidc_flow_security import create_oidc_login_challenge


class OIDCLoginAttemptError(ValueError):
    """Raised for invalid login-attempt configuration or persistence."""


def _utc(value: datetime | None) -> datetime:
    result = value or datetime.now(timezone.utc)
    if not isinstance(result, datetime) or result.tzinfo is None:
        raise OIDCLoginAttemptError("Timestamps must be timezone-aware")
    return result.astimezone(timezone.utc)


def _digest(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise OIDCLoginAttemptError("OIDC state and nonce are required")
    try:
        raw = value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise OIDCLoginAttemptError("OIDC state and nonce must be ASCII") from exc
    return hashlib.sha256(raw).hexdigest()


def _fernet(key: bytes | str) -> Fernet:
    try:
        return Fernet(key.encode("ascii") if isinstance(key, str) else key)
    except (TypeError, ValueError) as exc:
        raise OIDCLoginAttemptError("A valid dedicated Fernet encryption key is required") from exc


def create_login_attempt(
    connection: sqlite3.Connection,
    encryption_key: bytes | str,
    *,
    now: datetime | None = None,
    ttl_seconds: int = 600,
) -> dict[str, str]:
    """Persist hashed state/nonce and encrypted verifier; return challenge once."""
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 30 <= ttl_seconds <= 900:
        raise OIDCLoginAttemptError("Login attempt TTL must be between 30 and 900 seconds")
    created = _utc(now)
    challenge = create_oidc_login_challenge()
    attempt_id = secrets.token_urlsafe(18)
    ciphertext = _fernet(encryption_key).encrypt(challenge.code_verifier.encode("ascii"))
    connection.execute(
        """INSERT INTO oidc_login_attempts
           (id, state_hash, nonce_hash, code_verifier_ciphertext, created_at, expires_at, consumed_at)
           VALUES (?, ?, ?, ?, ?, ?, NULL)""",
        (
            attempt_id,
            _digest(challenge.state),
            _digest(challenge.nonce),
            ciphertext,
            created.isoformat(),
            (created + timedelta(seconds=ttl_seconds)).isoformat(),
        ),
    )
    return {
        "attempt_id": attempt_id,
        "state": challenge.state,
        "nonce": challenge.nonce,
        "code_challenge": challenge.code_challenge,
        "code_challenge_method": challenge.code_challenge_method,
        "expires_at": (created + timedelta(seconds=ttl_seconds)).isoformat(),
    }


def consume_login_attempt(
    connection: sqlite3.Connection,
    encryption_key: bytes | str,
    *,
    received_state: str,
    received_nonce: str,
    now: datetime | None = None,
) -> dict[str, str] | None:
    """Consume a matching, unexpired attempt once and return its PKCE verifier."""
    current = _utc(now).isoformat()
    try:
        state_hash = _digest(received_state)
        nonce_hash = _digest(received_nonce)
        cipher = _fernet(encryption_key)
    except OIDCLoginAttemptError:
        return None

    row = connection.execute(
        """SELECT id, nonce_hash, code_verifier_ciphertext
           FROM oidc_login_attempts
           WHERE state_hash=? AND consumed_at IS NULL AND expires_at > ?""",
        (state_hash, current),
    ).fetchone()
    if row is None or not secrets.compare_digest(row[1], nonce_hash):
        return None

    cursor = connection.execute(
        """UPDATE oidc_login_attempts SET consumed_at=?
           WHERE id=? AND consumed_at IS NULL AND expires_at > ?""",
        (current, row[0], current),
    )
    if cursor.rowcount != 1:
        return None
    try:
        verifier = cipher.decrypt(row[2]).decode("ascii")
    except (InvalidToken, UnicodeDecodeError):
        return None
    return {"attempt_id": row[0], "code_verifier": verifier}
