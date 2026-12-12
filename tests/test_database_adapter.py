import sqlite3

from core.database import SQLiteDatabase


def test_sqlite_adapter_uses_configured_path_and_row_factory(tmp_path):
    database_path = tmp_path / "nested" / "tnmaa.sqlite3"
    database = SQLiteDatabase(database_path)

    with database.connect() as connection:
        connection.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, title TEXT)")
        connection.execute("INSERT INTO sample(title) VALUES (?)", ("Souk",))
        row = connection.execute("SELECT id, title FROM sample").fetchone()

    assert database_path.is_file()
    assert isinstance(row, sqlite3.Row)
    assert row["title"] == "Souk"


def test_sqlite_adapter_enables_foreign_keys(tmp_path):
    database = SQLiteDatabase(tmp_path / "foreign_keys.sqlite3")
    with database.connect() as connection:
        enabled = connection.execute("PRAGMA foreign_keys").fetchone()[0]
    assert enabled == 1


def test_sqlite_adapter_applies_connection_timeout(tmp_path):
    database = SQLiteDatabase(tmp_path / "timeout.sqlite3", timeout=7.5)
    with database.connect() as connection:
        assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 7500
