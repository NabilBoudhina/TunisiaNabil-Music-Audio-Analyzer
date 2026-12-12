import sqlite3

from backend.migrations.v1_7_0_google_identity import VERSION, upgrade


def make_db():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE analyses (id INTEGER PRIMARY KEY, file_name TEXT, result_json TEXT)")
    db.execute("CREATE TABLE projects (id INTEGER PRIMARY KEY, name TEXT)")
    db.execute("CREATE TABLE analysis_jobs (id TEXT PRIMARY KEY, status TEXT)")
    db.execute("INSERT INTO analyses VALUES(1,'song.mp3','{\\\"lufs\\\":-8.2}')")
    db.execute("INSERT INTO projects VALUES(1,'Research')")
    db.execute("INSERT INTO analysis_jobs VALUES('j1','completed')")
    db.commit()
    return db


def test_upgrade_adds_identity_tables_and_keeps_legacy_unassigned():
    db = make_db()
    result = upgrade(db)
    assert result["version"] == VERSION
    assert set(result["added_columns"]) == {"analyses", "projects", "analysis_jobs"}
    assert db.execute("SELECT owner_user_id FROM analyses WHERE id=1").fetchone()[0] is None
    assert db.execute("SELECT owner_user_id FROM projects WHERE id=1").fetchone()[0] is None
    assert db.execute("SELECT result_json FROM analyses WHERE id=1").fetchone()[0] == '{\\\"lufs\\\":-8.2}'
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
    db.execute("CREATE TRIGGER fail_owner_column BEFORE ALTER TABLE analyses BEGIN SELECT RAISE(ABORT, 'forced failure'); END")
    try:
        upgrade(db)
    except sqlite3.DatabaseError:
        pass
    else:
        raise AssertionError("expected migration failure")
    assert db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").fetchone() is None
    columns = {r[1] for r in db.execute("PRAGMA table_info(analyses)")}
    assert "owner_user_id" not in columns
