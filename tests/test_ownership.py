import sqlite3

import pytest
from types import SimpleNamespace

import backend.main as main

from backend.migrations.v1_7_0_google_identity import upgrade
from backend.ownership import (
    OwnedResourceNotFound,
    OwnershipSchemaUnavailable,
    require_owner_column,
    fetch_owned_record,
    require_owned_record,
    same_owner,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE analyses (id INTEGER PRIMARY KEY, created_at TEXT, file_name TEXT, result_json TEXT)"
    )
    upgrade(connection)
    connection.execute(
        """INSERT INTO users
           (id, oidc_issuer, google_sub, email, email_verified, status, created_at, updated_at)
           VALUES ('u1','https://accounts.google.com','s1','one@example.test',1,'active','t','t')"""
    )
    connection.execute(
        """INSERT INTO users
           (id, oidc_issuer, google_sub, email, email_verified, status, created_at, updated_at)
           VALUES ('u2','https://accounts.google.com','s2','two@example.test',1,'active','t','t')"""
    )
    connection.execute(
        "INSERT INTO analyses(id, created_at, file_name, result_json, owner_user_id) VALUES(1,'t','one.mp3','{}','u1')"
    )
    connection.execute(
        "INSERT INTO analyses(id, created_at, file_name, result_json, owner_user_id) VALUES(2,'t','two.mp3','{}','u2')"
    )
    yield connection
    connection.close()


def test_owner_schema_guard_accepts_migrated_table(db):
    require_owner_column(db, "analyses")


def test_owner_schema_guard_fails_closed_for_legacy_table():
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE analyses (id INTEGER PRIMARY KEY, file_name TEXT)"
    )
    with pytest.raises(OwnershipSchemaUnavailable, match="migration is required"):
        require_owner_column(connection, "analyses")
    with pytest.raises(OwnershipSchemaUnavailable, match="migration is required"):
        fetch_owned_record(connection, "analyses", 1, "u1")
    connection.close()


def test_owner_schema_guard_rejects_unapproved_table(db):
    with pytest.raises(ValueError):
        require_owner_column(db, "analyses; DROP TABLE users")


def test_owner_can_fetch_own_record(db):
    row = fetch_owned_record(db, "analyses", 1, "u1")
    assert row is not None
    assert row[0] == 1


def test_legacy_null_owner_record_is_never_visible_to_authenticated_owner(db):
    db.execute(
        "INSERT INTO analyses(id, created_at, file_name, result_json, owner_user_id) "
        "VALUES(3,'t','legacy.mp3','{}',NULL)"
    )
    assert fetch_owned_record(db, "analyses", 3, "u1") is None
    assert fetch_owned_record(db, "analyses", 3, "u2") is None


def test_foreign_owner_and_missing_record_are_indistinguishable(db):
    assert fetch_owned_record(db, "analyses", 2, "u1") is None
    assert fetch_owned_record(db, "analyses", 999, "u1") is None
    with pytest.raises(OwnedResourceNotFound, match="Resource not found"):
        require_owned_record(db, "analyses", 2, "u1")


def test_rejects_unapproved_table_names_and_missing_owner(db):
    with pytest.raises(ValueError):
        fetch_owned_record(db, "analyses; DROP TABLE users", 1, "u1")
    with pytest.raises(ValueError):
        fetch_owned_record(db, "analyses", 1, "")


def test_related_records_must_share_one_nonempty_owner():
    assert same_owner("u1", "u1")
    assert not same_owner("u1", "u2")
    assert not same_owner("u1", None)
    assert not same_owner("u1")


def test_authenticated_benchmark_link_requires_same_owner(monkeypatch):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE analyses (id INTEGER PRIMARY KEY, created_at TEXT, file_name TEXT, result_json TEXT)"
    )
    connection.execute(
        """CREATE TABLE benchmark_tracks (
            id INTEGER PRIMARY KEY, benchmark_set_id INTEGER, year INTEGER,
            linked_analysis_id INTEGER, role TEXT
        )"""
    )
    upgrade(connection)
    for user_id, subject in (("u1", "s1"), ("u2", "s2")):
        connection.execute(
            """INSERT INTO users
               (id, oidc_issuer, google_sub, email, email_verified, status, created_at, updated_at)
               VALUES(?, 'https://accounts.google.com', ?, '', 1, 'active', 't', 't')""",
            (user_id, subject),
        )
    connection.execute(
        "INSERT INTO analyses(id,created_at,file_name,result_json,owner_user_id) VALUES(1,'t','mine.mp3','{}','u1')"
    )
    connection.execute(
        "INSERT INTO analyses(id,created_at,file_name,result_json,owner_user_id) VALUES(2,'t','theirs.mp3','{}','u2')"
    )
    connection.execute(
        "INSERT INTO benchmark_tracks(id,benchmark_set_id,year,role,owner_user_id) VALUES(10,1,2025,'experimental','u1')"
    )
    # Commit fixture rows before exercising a route whose transaction should
    # roll back only its own failed operation.
    connection.commit()
    monkeypatch.setattr(main, "conn", lambda: connection)
    request = SimpleNamespace(state=SimpleNamespace(user={"user_id": "u1"}))

    with pytest.raises(main.HTTPException) as exc:
        main.link_benchmark_analysis(10, {"analysis_id": 2}, request)
    assert exc.value.status_code == 404

    result = main.link_benchmark_analysis(10, {"analysis_id": 1}, request)
    assert result["linked_analysis_id"] == 1
    connection.close()


def test_authenticated_benchmark_link_fails_closed_without_owner_schema(monkeypatch):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE analyses (id INTEGER PRIMARY KEY, created_at TEXT, file_name TEXT, result_json TEXT)"
    )
    connection.execute(
        "CREATE TABLE benchmark_tracks (id INTEGER PRIMARY KEY, linked_analysis_id INTEGER)"
    )
    monkeypatch.setattr(main, "conn", lambda: connection)
    request = SimpleNamespace(state=SimpleNamespace(user={"user_id": "u1"}))

    with pytest.raises(main.HTTPException) as exc:
        main.link_benchmark_analysis(10, {"analysis_id": 1}, request)
    assert exc.value.status_code == 503
    connection.close()


def test_youtube_snapshot_persistence_is_owner_scoped(monkeypatch):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE analyses (id INTEGER PRIMARY KEY, created_at TEXT, file_name TEXT, result_json TEXT)"
    )
    connection.execute(
        "CREATE TABLE benchmark_tracks (id INTEGER PRIMARY KEY, benchmark_set_id INTEGER, year INTEGER, title TEXT, role TEXT)"
    )
    connection.execute(
        """CREATE TABLE youtube_videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL UNIQUE,
            benchmark_track_id INTEGER UNIQUE, video_title TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        )"""
    )
    connection.execute(
        """CREATE TABLE youtube_metric_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT, video_id TEXT NOT NULL,
            snapshot_date TEXT NOT NULL, views REAL, impressions REAL,
            impressions_ctr_pct REAL, watch_time_hours REAL,
            average_view_duration_seconds REAL, average_percentage_viewed REAL,
            likes REAL, comments REAL, shares REAL, subscribers_gained REAL,
            data_source TEXT NOT NULL DEFAULT 'manual',
            source_file_name TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL, UNIQUE(video_id,snapshot_date)
        )"""
    )
    upgrade(connection)
    for user_id, subject in (("u1", "s1"), ("u2", "s2")):
        connection.execute(
            """INSERT INTO users
               (id, oidc_issuer, google_sub, email, email_verified, status, created_at, updated_at)
               VALUES(?, 'https://accounts.google.com', ?, '', 1, 'active', 't', 't')""",
            (user_id, subject),
        )
    connection.execute(
        "INSERT INTO benchmark_tracks(id,benchmark_set_id,year,title,role,owner_user_id) VALUES(10,1,2025,'Mine','experimental','u1')"
    )
    connection.commit()
    monkeypatch.setattr(main, "conn", lambda: connection)
    from backend.youtube_analytics import normalize_snapshot
    item = normalize_snapshot({
        "video_id": "AbCdEf12345", "snapshot_date": "2026-12-12",
        "views": 120, "impressions": 200, "benchmark_track_id": 10,
    })
    saved = main._save_youtube_snapshot(item, owner_user_id="u1")
    assert saved["owner_user_id"] == "u1"

    with pytest.raises(main.HTTPException) as exc:
        main._save_youtube_snapshot(item, owner_user_id="u2")
    assert exc.value.status_code == 404
    assert connection.execute(
        "SELECT COUNT(*) FROM youtube_metric_snapshots WHERE owner_user_id='u1'"
    ).fetchone()[0] == 1
    connection.close()
