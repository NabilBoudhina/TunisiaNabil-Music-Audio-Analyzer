import json
import sqlite3

import pytest

from core.storage_backup import create_backup, restore_backup, verify_backup


def make_database(path):
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE samples (id INTEGER PRIMARY KEY, title TEXT NOT NULL)")
        connection.execute("INSERT INTO samples(title) VALUES (?)", ("يا حسرة",))


def test_backup_verify_and_restore_round_trip(tmp_path):
    database = tmp_path / "source.sqlite3"
    backup = tmp_path / "backups" / "snapshot.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    make_database(database)

    result = create_backup(database, backup)
    assert result["format"] == "tnmaa-sqlite-backup-v1"
    assert verify_backup(backup)["valid"] is True

    restore_result = restore_backup(backup, restored)
    assert restore_result["restored"] is True
    with sqlite3.connect(restored) as connection:
        row = connection.execute("SELECT title FROM samples").fetchone()
    assert row[0] == "يا حسرة"


def test_backup_refuses_to_replace_existing_recovery_point(tmp_path):
    database = tmp_path / "source.sqlite3"
    backup = tmp_path / "snapshot.sqlite3"
    make_database(database)
    create_backup(database, backup)

    with pytest.raises(FileExistsError):
        create_backup(database, backup)


def test_verify_detects_tampering(tmp_path):
    database = tmp_path / "source.sqlite3"
    backup = tmp_path / "snapshot.sqlite3"
    make_database(database)
    create_backup(database, backup)

    with backup.open("ab") as stream:
        stream.write(b"tampered")

    with pytest.raises(ValueError, match="SHA-256"):
        verify_backup(backup)


def test_restore_refuses_overwrite_by_default(tmp_path):
    database = tmp_path / "source.sqlite3"
    backup = tmp_path / "snapshot.sqlite3"
    target = tmp_path / "existing.sqlite3"
    make_database(database)
    create_backup(database, backup)
    target.write_bytes(b"keep me")

    with pytest.raises(FileExistsError):
        restore_backup(backup, target)
    assert target.read_bytes() == b"keep me"
