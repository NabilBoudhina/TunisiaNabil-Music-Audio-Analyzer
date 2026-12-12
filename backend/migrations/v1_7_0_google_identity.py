"""Additive TNMAA v1.7.0 identity schema migration.

This migration is intentionally NOT invoked by application startup. Run it only
against a verified backup after the migration and restore tests have passed.
Legacy records remain owner_user_id=NULL; this module never claims ownership.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

VERSION = "2026_12_12_google_identity_foundation"
DESCRIPTION = "Create Google OIDC identity/session/audit tables and nullable ownership roots"

# Every table holding private user data or a child record gets an explicit
# owner column. Child ownership must be written from and checked against its
# parent on every read/write; the column is a defence-in-depth invariant.
OWNED_TABLES = (
    "analyses",
    "analysis_jobs",
    "source_separation_jobs",
    "source_stem_analyses",
    "projects",
    "project_analyses",
    "analysis_sessions",
    "benchmark_sets",
    "benchmark_tracks",
    "timbre_dataset_annotations",
    "timbre_annotation_reviews",
    "multi_instrument_presence_labels",
    "youtube_videos",
    "youtube_metric_snapshots",
    "youtube_ad_campaign_daily",
    "youtube_traffic_source_daily",
    "youtube_retention_points",
    "youtube_music_sections",
    "dataset_recording_metadata",
    "external_test_annotations",
    "external_test_reviews",
    "external_test_runs",
)


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row is not None


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')}


def upgrade(connection: sqlite3.Connection) -> dict:
    """Apply the additive identity foundation once, leaving legacy ownership NULL.

    The caller owns the connection and must ensure it is not concurrently used.
    A savepoint makes the operation atomic. If the caller already has an outer
    transaction, the savepoint remains inside it; otherwise releasing the
    outermost savepoint commits according to SQLite transaction semantics.
    """
    if not isinstance(connection, sqlite3.Connection):
        raise TypeError("upgrade requires a sqlite3.Connection")

    connection.execute("SAVEPOINT tnmaa_identity_v170")
    added_columns: list[str] = []
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)
        applied = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version=?", (VERSION,)
        ).fetchone()
        if applied:
            connection.execute("RELEASE SAVEPOINT tnmaa_identity_v170")
            return {"version": VERSION, "already_applied": True, "added_columns": []}

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                oidc_issuer TEXT NOT NULL,
                google_sub TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                email_verified INTEGER NOT NULL DEFAULT 0 CHECK(email_verified IN (0,1)),
                display_name TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active','disabled','pending')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(oidc_issuer, google_sub)
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                session_token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                last_seen_at TEXT
            )
        """)
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_user_sessions_user_expiry "
            "ON user_sessions(user_id, expires_at, revoked_at)"
        )
        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor_user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
                action TEXT NOT NULL,
                resource_type TEXT NOT NULL DEFAULT '',
                resource_id TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                metadata_json TEXT NOT NULL DEFAULT '{}'
            )
        """)
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_audit_events_actor_time "
            "ON audit_events(actor_user_id, created_at)"
        )

        for table in OWNED_TABLES:
            if not _table_exists(connection, table):
                continue
            if "owner_user_id" not in _columns(connection, table):
                connection.execute(
                    f'ALTER TABLE "{table}" ADD COLUMN owner_user_id TEXT '
                    "REFERENCES users(id) ON DELETE RESTRICT"
                )
                added_columns.append(table)
            connection.execute(
                f'CREATE INDEX IF NOT EXISTS "idx_{table}_owner_user_id" '
                f'ON "{table}"(owner_user_id)'
            )

        now = datetime.now(timezone.utc).isoformat()
        connection.execute(
            "INSERT INTO schema_migrations(version, applied_at, description) "
            "VALUES(?,?,?)",
            (VERSION, now, DESCRIPTION),
        )
        connection.execute("RELEASE SAVEPOINT tnmaa_identity_v170")
        return {
            "version": VERSION,
            "already_applied": False,
            "added_columns": added_columns,
        }
    except Exception:
        connection.execute("ROLLBACK TO SAVEPOINT tnmaa_identity_v170")
        connection.execute("RELEASE SAVEPOINT tnmaa_identity_v170")
        raise
