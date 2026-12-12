import sqlite3

from backend.migrations.v1_7_0_google_identity import VERSION, upgrade


def make_db():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE analyses (id INTEGER PRIMARY KEY, file_name TEXT, result_json TEXT)")
    db.execute("CREATE TABLE projects (id INTEGER PRIMARY KEY, name TEXT)")
    db.execute("CREATE TABLE analysis_jobs (id TEXT PRIMARY KEY, status TEXT)")
    db.execute("CREATE TABLE youtube_metric_snapshots (id INTEGER PRIMARY KEY, video_id TEXT)")
    db.execute("CREATE TABLE timbre_dataset_annotations (id INTEGER PRIMARY KEY, feature_json TEXT)")
    db.execute("CREATE TABLE external_test_runs (id INTEGER PRIMARY KEY, result_json TEXT)")
    db.execute("INSERT INTO analyses VALUES(1,'song.mp3','{\\\\\\\"lufs\\\\\\\":-8.2}')")
    db.execute("INSERT INTO projects VALUES(1,'Research')")
    db.execute("INSERT INTO analysis_jobs VALUES('j1','completed')")
    db.execute("INSERT INTO youtube_metric_snapshots VALUES(1,'video123')")
    db.execute("INSERT INTO timbre_dataset_annotations VALUES(1,'{}')")
    db.execute("INSERT INTO external_test_runs VALUES(1,'{}')")
    db.commit()
    return db


def test_upgrade_adds_identity_tables_and_keeps_legacy_unassigned():
    db = make_db()
    result = upgrade(db)
    assert result["version"] == VERSION
    assert set(result["added_columns"]) == {
        "analyses", "projects", "analysis_jobs",
        "youtube_metric_snapshots", "timbre_dataset_annotations", "external_test_runs",
    }
    assert db.execute("SELECT owner_user_id FROM analyses WHERE id=1").fetchone()[0] is None
    assert db.execute("SELECT owner_user_id FROM projects WHERE id=1").fetchone()[0] is None
    assert db.execute("SELECT owner_user_id FROM youtube_metric_snapshots WHERE id=1").fetchone()[0] is None
    assert db.execute("SELECT owner_user_id FROM timbre_dataset_annotations WHERE id=1").fetchone()[0] is None
    assert db.execute("SELECT result_json FROM analyses WHERE id=1").fetchone()[0] == '{\\\\\\\"lufs\\\\\\\":-8.2}'
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "user_sessions", "audit_events", "schema_migrations"} <= tables


def test_upgrade_is_idempotent():
    db = make_db()
    first = upgrade(db)
    second = upgrade(db)
    assert first["already_applied"] is False
    assert second == {"version": VERSION, "already_applied": True, "added_columns": []}
    assert db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] == 1


def test_google_subject_unique_but_email_can_be_shared():
    db = make_db()
    upgrade(db)
    db.execute("INSERT INTO users(id,oidc_issuer,google_sub,email,created_at,updated_at) VALUES('u1','https://accounts.google.com','sub1','same@example.com','t','t')")
    db.execute("INSERT INTO users(id,oidc_issuer,google_sub,email,created_at,updated_at) VALUES('u2','https://accounts.google.com','sub2','same@example.com','t','t')")
    try:
        db.execute("INSERT INTO users(id,oidc_issuer,google_sub,created_at,updated_at) VALUES('u3','https://accounts.google.com','sub1','t','t')")
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("duplicate issuer/Google subject must be rejected")


def test_upgrade_failure_rolls_back_schema_changes():
    db = make_db()
    db.execute("CREATE TABLE idx_analyses_owner_user_id (collision INTEGER)")
    try:
        upgrade(db)
    except sqlite3.DatabaseError:
        pass
    else:
        raise AssertionError("expected migration failure")
    assert db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").fetchone() is None
    columns = {r[1] for r in db.execute("PRAGMA table_info(analyses)")}
    assert "owner_user_id" not in columns


def test_every_private_data_table_receives_owner_column():
    from backend.migrations.v1_7_0_google_identity import OWNED_TABLES

    db = sqlite3.connect(":memory:")
    for table in OWNED_TABLES:
        db.execute(f'CREATE TABLE "{table}" (id TEXT PRIMARY KEY)')
    upgrade(db)
    for table in OWNED_TABLES:
        columns = {row[1] for row in db.execute(f'PRAGMA table_info("{table}")')}
        assert "owner_user_id" in columns, table
        assert db.execute(f'SELECT owner_user_id FROM "{table}"').fetchall() == []
