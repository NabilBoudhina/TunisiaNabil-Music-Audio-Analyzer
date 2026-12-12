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
    "timbre_dataset_annotations": "id",
    "external_test_annotations": "id",
    "external_test_runs": "id",
}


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
