"""Add short-lived, one-time Google OIDC login-attempt storage (v1.7.1).

This migration is not invoked automatically. Apply only after a verified backup.
It does not alter the production database or enable login routes.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

VERSION = "2026_12_12_oidc_login_attempts"
DESCRIPTION = "Add one-time OIDC login attempt storage"


def upgrade(connection: sqlite3.Connection) -> dict:
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("upgrade requires a sqlite3.Connection")
    connection.execute("SAVEPOINT tnmaa_oidc_attempts_v171")
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)
        if connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version=?", (VERSION,)
        ).fetchone():
            connection.execute("RELEASE SAVEPOINT tnmaa_oidc_attempts_v171")
            return {"version": VERSION, "already_applied": True}
        connection.execute("""
            CREATE TABLE IF NOT EXISTS oidc_login_attempts (
                id TEXT PRIMARY KEY,
                state_hash TEXT NOT NULL UNIQUE,
                nonce_hash TEXT NOT NULL,
                code_verifier_ciphertext BLOB NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                consumed_at TEXT
            )
        """)
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_oidc_attempt_expiry "
            "ON oidc_login_attempts(expires_at, consumed_at)"
        )
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at, description) VALUES(?,?,?)",
            (VERSION, datetime.now(timezone.utc).isoformat(), DESCRIPTION),
        )
        connection.execute("RELEASE SAVEPOINT tnmaa_oidc_attempts_v171")
        return {"version": VERSION, "already_applied": False}
    except Exception:
        connection.execute("ROLLBACK TO SAVEPOINT tnmaa_oidc_attempts_v171")
        connection.execute("RELEASE SAVEPOINT tnmaa_oidc_attempts_v171")
        raise
