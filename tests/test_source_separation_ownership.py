import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

import backend.main as main
from backend.migrations.v1_7_0_google_identity import upgrade


@pytest.fixture
def owned_separation_db(tmp_path, monkeypatch):
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("""
        CREATE TABLE source_separation_jobs (
            id TEXT PRIMARY KEY, created_at TEXT NOT NULL,
            source_file_name TEXT NOT NULL, source_sha256 TEXT NOT NULL,
            model_name TEXT NOT NULL, status TEXT NOT NULL,
            output_dir TEXT NOT NULL, stems_json TEXT NOT NULL,
            log_text TEXT NOT NULL DEFAULT '', separation_note TEXT NOT NULL DEFAULT ''
        )
    """)
    connection.execute("""
        CREATE TABLE source_stem_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL, stem_name TEXT NOT NULL,
            stem_sha256 TEXT NOT NULL, analyzed_at TEXT NOT NULL,
            result_json TEXT NOT NULL, UNIQUE(job_id, stem_name)
        )
    """)
    upgrade(connection)
    for user_id, subject in (("u1", "s1"), ("u2", "s2")):
        connection.execute(
            """INSERT INTO users
               (id, oidc_issuer, google_sub, email, email_verified, status, created_at, updated_at)
               VALUES(?, 'https://accounts.google.com', ?, '', 1, 'active', 't', 't')""",
            (user_id, subject),
        )

    data_dir = tmp_path / "data"
    jobs_root = data_dir / "source_separation" / "jobs"
    rows = []
    for job_id, owner in (("job-one", "u1"), ("job-two", "u2")):
        job_dir = jobs_root / job_id / "separated"
        job_dir.mkdir(parents=True)
        stem_path = job_dir / "vocals.wav"
        stem_path.write_bytes(b"test audio stem " + owner.encode())
        from hashlib import sha256
        digest = sha256(stem_path.read_bytes()).hexdigest()
        stem = {
            "vocals": {
                "relative_path": stem_path.relative_to(data_dir).as_posix(),
                "size_bytes": stem_path.stat().st_size,
                "sha256": digest,
            }
        }
        connection.execute(
            """INSERT INTO source_separation_jobs
               (id, created_at, source_file_name, source_sha256, model_name,
                status, output_dir, stems_json, separation_note, owner_user_id)
               VALUES(?, 't', ?, ?, 'htdemucs', 'completed', ?, ?, '', ?)""",
            (job_id, f"{job_id}.mp3", "source-" + owner, str(job_dir),
             json.dumps(stem), owner),
        )
        result = {
            "job_id": job_id,
            "analysis": {"integrated_lufs_ebu_r128": -12.0},
            "specialized_summary": {},
        }
        connection.execute(
            """INSERT INTO source_stem_analyses
               (job_id, stem_name, stem_sha256, analyzed_at, result_json, owner_user_id)
               VALUES(?, 'vocals', ?, 't', ?, ?)""",
            (job_id, digest, json.dumps(result), owner),
        )
    connection.commit()
    monkeypatch.setattr(main, "conn", lambda: connection)
    monkeypatch.setattr(main, "DATA_DIR", data_dir)
    yield connection
    connection.close()


def request_for(owner):
    return SimpleNamespace(state=SimpleNamespace(user={"user_id": owner}))


def test_source_separation_job_list_is_owner_scoped(owned_separation_db):
    rows = main.list_source_separation_jobs(request_for("u1"))
    assert [row["job_id"] for row in rows] == ["job-one"]


def test_source_separation_download_rejects_foreign_job(owned_separation_db):
    with pytest.raises(main.HTTPException) as exc:
        main.download_source_separation_stem("job-two", "vocals", request_for("u1"))
    assert exc.value.status_code == 404


def test_source_separation_analysis_rejects_foreign_job(owned_separation_db):
    with pytest.raises(main.HTTPException) as exc:
        main.analyze_separated_stems("job-two", request_for("u1"))
    assert exc.value.status_code == 404


def test_source_separation_analysis_listing_rejects_foreign_job(owned_separation_db):
    with pytest.raises(main.HTTPException) as exc:
        main.list_separated_stem_analyses("job-two", request_for("u1"))
    assert exc.value.status_code == 404


def test_source_separation_comparison_rejects_mixed_owners(owned_separation_db):
    with pytest.raises(main.HTTPException) as exc:
        main.compare_separated_stems("job-one", "job-two", "vocals", request_for("u1"))
    assert exc.value.status_code == 404


def test_source_separation_csv_export_is_owner_scoped(owned_separation_db):
    with pytest.raises(main.HTTPException) as exc:
        main.export_separated_stem_analyses_csv(request_for("u3"))
    assert exc.value.status_code == 404


def test_source_separation_csv_export_contains_only_owned_rows(owned_separation_db):
    response = main.export_separated_stem_analyses_csv(request_for("u1"))
    body = response.body.decode("utf-8-sig")
    assert "job-one.mp3" in body
    assert "job-two.mp3" not in body


def test_source_separation_comparison_csv_rejects_foreign_job(owned_separation_db):
    with pytest.raises(main.HTTPException) as exc:
        main.export_stem_comparison_csv(
            "job-one", "job-two", "vocals", request_for("u1")
        )
    assert exc.value.status_code == 404


def test_source_separation_job_list_does_not_return_legacy_unowned_rows(owned_separation_db):
    owned_separation_db.execute(
        """INSERT INTO source_separation_jobs
           (id, created_at, source_file_name, source_sha256, model_name,
            status, output_dir, stems_json, separation_note, owner_user_id)
           VALUES('legacy-job', 't', 'legacy.mp3', 'legacy', 'htdemucs',
                  'completed', '/tmp/legacy', '{}', '', NULL)"""
    )
    owned_separation_db.commit()
    rows = main.list_source_separation_jobs(request_for("u1"))
    assert [row["job_id"] for row in rows] == ["job-one"]
