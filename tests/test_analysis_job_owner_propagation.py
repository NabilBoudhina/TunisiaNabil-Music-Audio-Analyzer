import sqlite3

import pytest

from backend import analysis_job_worker as worker


def _job_database(path, *, ownership_columns=True):
    connection = sqlite3.connect(path)
    owner_column = ", owner_user_id TEXT" if ownership_columns else ""
    connection.execute(
        "CREATE TABLE analysis_jobs ("
        "id TEXT PRIMARY KEY, status TEXT NOT NULL, result_analysis_id INTEGER, "
        "fencing_token INTEGER NOT NULL DEFAULT 0, last_error TEXT DEFAULT '', "
        "updated_at TEXT" + owner_column + ")"
    )
    analysis_owner_column = ", owner_user_id TEXT" if ownership_columns else ""
    connection.execute(
        "CREATE TABLE analyses (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "created_at TEXT NOT NULL, file_name TEXT NOT NULL, result_json TEXT NOT NULL"
        + analysis_owner_column + ")"
    )
    connection.commit()
    connection.close()


def test_worker_finalization_propagates_job_owner(tmp_path, monkeypatch):
    database = tmp_path / "owned.sqlite"
    _job_database(database)
    monkeypatch.setattr(worker, "DATABASE_PATH", database)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "INSERT INTO analysis_jobs(id,status,result_analysis_id,fencing_token,owner_user_id) "
            "VALUES('job-1','running',NULL,7,'user-1')"
        )
    analysis_id = worker.finalize("job-1", "song.mp3", {"ok": True}, 7, "user-1")
    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT owner_user_id FROM analyses WHERE id=?", (analysis_id,)
        ).fetchone()
        job = connection.execute(
            "SELECT result_analysis_id,status FROM analysis_jobs WHERE id='job-1'"
        ).fetchone()
    assert row == ("user-1",)
    assert job == (analysis_id, "completed")


def test_worker_refuses_owned_result_when_analysis_owner_column_missing(tmp_path, monkeypatch):
    database = tmp_path / "legacy.sqlite"
    _job_database(database, ownership_columns=False)
    monkeypatch.setattr(worker, "DATABASE_PATH", database)
    with sqlite3.connect(database) as connection:
        connection.execute(
            "INSERT INTO analysis_jobs(id,status,result_analysis_id,fencing_token) "
            "VALUES('job-2','running',NULL,3)"
        )
        connection.execute(
            "ALTER TABLE analysis_jobs ADD COLUMN owner_user_id TEXT"
        )
        connection.execute(
            "UPDATE analysis_jobs SET owner_user_id='user-2' WHERE id='job-2'"
        )
    with pytest.raises(RuntimeError, match="ownership schema unavailable"):
        worker.finalize("job-2", "song.mp3", {"ok": True}, 3, "user-2")
    with sqlite3.connect(database) as connection:
        count = connection.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]
    assert count == 0
