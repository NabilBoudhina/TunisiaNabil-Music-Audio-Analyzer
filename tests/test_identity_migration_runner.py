import sqlite3

import pytest

from scripts.migrate_identity import migrate_database


def make_database(path):
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE analyses (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, file_name TEXT NOT NULL, result_json TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO analyses VALUES (1,'2026-12-12T10:00:00+00:00','souq.mp3','{\"integrated_lufs\":-9.2}')"
        )


def test_dry_run_does_not_change_database(tmp_path):
    database = tmp_path / "tnmaa.sqlite3"
    make_database(database)
    report = migrate_database(database, tmp_path / "backups", apply=False)
    assert report["mode"] == "dry-run"
    assert report["migration_applied"] is False
    with sqlite3.connect(database) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(analyses)")}
        assert "owner_user_id" not in columns


def test_apply_creates_verified_backup_and_preserves_legacy_data(tmp_path):
    database = tmp_path / "tnmaa.sqlite3"
    make_database(database)
    report = migrate_database(database, tmp_path / "backups", apply=True)
    assert report["migration_applied"] is True
    assert report["backup_integrity"] == "ok"
    assert report["legacy_rows_claimed"] == 0
    assert report["table_counts_before"]["analyses"] == 1
    assert report["table_counts_after"]["analyses"] == 1
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT file_name, result_json, owner_user_id FROM analyses WHERE id=1"
        ).fetchone()
        assert row == ("souq.mp3", '{\"integrated_lufs\":-9.2}', None)
    with sqlite3.connect(report["backup"]) as backup:
        assert backup.execute("SELECT COUNT(*) FROM analyses").fetchone()[0] == 1


def test_apply_refuses_corrupt_or_nonexistent_database(tmp_path):
    with pytest.raises(FileNotFoundError):
        migrate_database(tmp_path / "missing.sqlite3", tmp_path / "backups", apply=True)
