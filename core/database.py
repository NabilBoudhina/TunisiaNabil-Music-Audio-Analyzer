"""SQLite connection and initialization boundary.

The existing v0.2/v0.3 analyses table is retained exactly; this module does not
perform destructive migrations or rewrite stored analysis JSON.

This is a connection adapter boundary only. TNMAA still uses SQLite-specific
SQL and has not been migrated to PostgreSQL or another database engine.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from core.config import DATABASE_PATH, ensure_runtime_directories


class SQLiteDatabase:
    """Create configured SQLite connections for the current TNMAA runtime."""

    def __init__(self, database_path: str | Path = DATABASE_PATH, *, timeout: float = 30.0) -> None:
        self.path = Path(database_path).expanduser().resolve()
        self.timeout = timeout

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.path), timeout=self.timeout)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        return connection


_default_database = SQLiteDatabase()


def connect() -> sqlite3.Connection:
    """Backward-compatible default connection factory."""
    ensure_runtime_directories()
    return _default_database.connect()


@contextmanager
def database_connection() -> Iterator[sqlite3.Connection]:
    connection = connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with database_connection() as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS analyses ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "created_at TEXT NOT NULL, "
            "file_name TEXT NOT NULL, "
            "result_json TEXT NOT NULL)"
        )
