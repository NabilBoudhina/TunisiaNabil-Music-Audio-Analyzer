"""SQLite connection and initialization boundary.

The existing v0.2/v0.3 analyses table is retained exactly; this module does not
perform destructive migrations or rewrite stored analysis JSON.
"""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from typing import Iterator
from core.config import DATABASE_PATH, ensure_runtime_directories


def connect() -> sqlite3.Connection:
    ensure_runtime_directories()
    connection = sqlite3.connect(str(DATABASE_PATH))
    connection.row_factory = sqlite3.Row
    return connection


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
