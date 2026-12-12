"""Persist verified Google identities without trusting caller-supplied profile data.

The caller must pass claims returned by verify_google_identity_token only.
Existing disabled accounts stay disabled; identity is keyed by issuer + subject,
never by email.
"""
from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.google_identity import GOOGLE_ISSUERS


class UserStoreError(ValueError):
    """Raised when verified identity claims cannot be safely persisted."""


def get_or_create_user(
    connection: sqlite3.Connection,
    verified_claims: dict[str, Any],
    *,
    now: datetime | None = None,
) -> dict[str, str]:
    if not isinstance(verified_claims, dict):
        raise UserStoreError("Verified Google claims are required")
    issuer = verified_claims.get("oidc_issuer")
    subject = verified_claims.get("google_sub")
    email = verified_claims.get("email")
    if issuer not in GOOGLE_ISSUERS:
        raise UserStoreError("Untrusted OIDC issuer")
    if not isinstance(subject, str) or not subject.strip():
        raise UserStoreError("Stable Google subject is required")
    if not isinstance(email, str) or not email.strip():
        raise UserStoreError("Verified email is required")
    if verified_claims.get("email_verified") is not True:
        raise UserStoreError("Email must be verified by Google")
    display_name = verified_claims.get("display_name") or ""
    if not isinstance(display_name, str):
        raise UserStoreError("Invalid display name")

    stamp = (now or datetime.now(timezone.utc))
    if stamp.tzinfo is None:
        raise UserStoreError("Timestamp must be timezone-aware")
    timestamp = stamp.astimezone(timezone.utc).isoformat()

    row = connection.execute(
        """SELECT id, status FROM users
           WHERE oidc_issuer=? AND google_sub=?""",
        (issuer, subject),
    ).fetchone()
    if row is None:
        user_id = str(uuid.uuid4())
        connection.execute(
            """INSERT INTO users
               (id, oidc_issuer, google_sub, email, email_verified,
                display_name, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, 1, ?, 'active', ?, ?)""",
            (user_id, issuer, subject, email.strip(), display_name.strip(), timestamp, timestamp),
        )
        action = "identity.user_created"
        status = "active"
    else:
        user_id, status = row
        connection.execute(
            """UPDATE users SET email=?, email_verified=1, display_name=?, updated_at=?
               WHERE id=?""",
            (email.strip(), display_name.strip(), timestamp, user_id),
        )
        action = "identity.user_login"
    connection.execute(
        """INSERT INTO audit_events
           (actor_user_id, action, resource_type, resource_id, created_at, metadata_json)
           VALUES (?, ?, 'user', ?, ?, '{}')""",
        (user_id, action, user_id, timestamp),
    )
    return {"user_id": user_id, "status": status}
