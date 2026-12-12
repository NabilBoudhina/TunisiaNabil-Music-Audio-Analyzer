"""Reusable fail-closed ownership checks for private TNMAA records.

Only identifiers in OWNED_RESOURCE_TABLES are accepted; caller-provided table
names are never interpolated into SQL. Missing and cross-owner records share
the same result to avoid resource enumeration.
"""
from __future__ import annotations

import sqlite3
from typing import Any


class OwnedResourceNotFound(LookupError):
    """The resource does not exist or is not owned by the current user."""


OWNED_RESOURCE_TABLES = {
    "analyses": "id",
    "analysis_jobs": "id",
    "source_separation_jobs": "id",
    "projects": "id",
    "analysis_sessions": "id",
    "benchmark_sets": "id",
    "benchmark_tracks": "id",
    "youtube_videos": "id",
    "youtube_metric_snapshots": "id",
    "youtube_ad_campaign_daily": "id",
    "youtube_traffic_source_daily": "id",
    "youtube_retention_points": "id",
    "youtube_music_sections": "id",
    "timbre_dataset_annotations": "id",
    "external_test_annotations": "id",
    "external_test_runs": "id",
}


class OwnershipSchemaUnavailable(RuntimeError):
    """Ownership columns are not installed; private access must fail closed."""


def require_owner_column(connection: sqlite3.Connection, table: str) -> None:
    """Require the ownership column before any owner-scoped query is attempted.

    The table name is validated against the same fixed allowlist used by the
    query helpers. This deliberately does not create or migrate schema.
    """
    if table not in OWNED_RESOURCE_TABLES:
        raise ValueError("Unsupported owned resource table")
    columns = {
        row[1]
        for row in connection.execute(f'PRAGMA table_info("{table}")')
    }
    if "owner_user_id" not in columns:
        raise OwnershipSchemaUnavailable(
            f"Ownership schema unavailable for {table}; migration is required"
        )


def fetch_owned_record(
    connection: sqlite3.Connection,
    table: str,
    resource_id: Any,
    owner_user_id: str,
) -> sqlite3.Row | tuple | None:
    """Return a row only when owned by owner_user_id; otherwise return None."""
    if table not in OWNED_RESOURCE_TABLES:
        raise ValueError("Unsupported owned resource table")
    if not isinstance(owner_user_id, str) or not owner_user_id.strip():
        raise ValueError("Authenticated owner_user_id is required")
    if resource_id is None:
        return None
    require_owner_column(connection, table)
    id_column = OWNED_RESOURCE_TABLES[table]
    return connection.execute(
        f'SELECT * FROM "{table}" WHERE "{id_column}"=? AND owner_user_id=?',
        (resource_id, owner_user_id),
    ).fetchone()


def require_owned_record(
    connection: sqlite3.Connection,
    table: str,
    resource_id: Any,
    owner_user_id: str,
) -> sqlite3.Row | tuple:
    """Raise the same not-found error for missing and foreign-owned resources."""
    row = fetch_owned_record(connection, table, resource_id, owner_user_id)
    if row is None:
        raise OwnedResourceNotFound("Resource not found")
    return row


def same_owner(*owner_ids: str | None) -> bool:
    """Return true only when all linked records have the same non-empty owner."""
    if len(owner_ids) < 2:
        return False
    if any(not isinstance(value, str) or not value.strip() for value in owner_ids):
        return False
    return all(value == owner_ids[0] for value in owner_ids[1:])
