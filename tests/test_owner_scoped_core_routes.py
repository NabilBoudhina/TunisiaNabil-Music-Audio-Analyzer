import sqlite3

from fastapi.testclient import TestClient

import backend.auth_routes as auth_routes
import backend.main as main
from backend.migrations.v1_7_0_google_identity import upgrade
from backend.migrations.v1_7_1_oidc_login_attempts import upgrade as upgrade_attempts
from backend.session_store import create_session


def prepare_authenticated_client(monkeypatch, tmp_path):
    database = tmp_path / "owner-scope.sqlite3"
    monkeypatch.setattr(main, "DB", database)
    monkeypatch.setattr(auth_routes, "DATABASE_PATH", database)
    monkeypatch.setattr(auth_routes, "_connection", main.conn)
    monkeypatch.setenv("TNMAA_ENFORCE_AUTH", "1")
    main.init_db()
    connection = main.conn()
    upgrade(connection)
    upgrade_attempts(connection)
    connection.execute(
        """INSERT INTO users
           (id,oidc_issuer,google_sub,email,email_verified,status,created_at,updated_at)
           VALUES ('u1','https://accounts.google.com','sub1','one@example.test',1,'active','t','t')"""
    )
    connection.execute(
        """INSERT INTO users
           (id,oidc_issuer,google_sub,email,email_verified,status,created_at,updated_at)
           VALUES ('u2','https://accounts.google.com','sub2','two@example.test',1,'active','t','t')"""
    )
    connection.execute(
        "INSERT INTO analyses(created_at,file_name,result_json,owner_user_id) VALUES('t','mine.mp3','{}','u1')"
    )
    connection.execute(
        "INSERT INTO analyses(created_at,file_name,result_json,owner_user_id) VALUES('t','theirs.mp3','{}','u2')"
    )
    connection.execute(
        "INSERT INTO projects(name,description,created_at,updated_at,owner_user_id) VALUES('Mine','','t','t','u1')"
    )
    connection.execute(
        "INSERT INTO projects(name,description,created_at,updated_at,owner_user_id) VALUES('Theirs','','t','t','u2')"
    )
    issued = create_session(connection, "u1")
    connection.commit()
    connection.close()
    client = TestClient(main.app, base_url="https://testserver")
    client.cookies.set("tnmaa_session", issued["token"])
    client.cookies.set("tnmaa_csrf", "csrf-token")
    return client


def test_owner_scope_filters_analysis_and_project_lists(monkeypatch, tmp_path):
    client = prepare_authenticated_client(monkeypatch, tmp_path)
    analyses = client.get("/api/analyses")
    projects = client.get("/api/projects")
    assert analyses.status_code == 200
    assert [item["file_name"] for item in analyses.json()] == ["mine.mp3"]
    assert projects.status_code == 200
    assert [item["name"] for item in projects.json()] == ["Mine"]


def test_owner_scope_hides_other_users_resources(monkeypatch, tmp_path):
    client = prepare_authenticated_client(monkeypatch, tmp_path)
    analysis = client.get("/api/analyses/2")
    project = client.get("/api/projects/2")
    assert analysis.status_code == 404
    assert project.status_code == 404


def test_new_projects_are_written_with_authenticated_owner(monkeypatch, tmp_path):
    client = prepare_authenticated_client(monkeypatch, tmp_path)
    response = client.post(
        "/api/projects",
        json={"name": "New owned project"},
        headers={"X-CSRF-Token": "csrf-token", "Origin": "https://testserver"},
    )
    assert response.status_code == 200
    assert response.json()["owner_user_id"] == "u1"


def test_source_separation_jobs_are_filtered_by_owner(monkeypatch, tmp_path):
    client = prepare_authenticated_client(monkeypatch, tmp_path)
    with main.conn() as connection:
        connection.execute(
            """INSERT INTO source_separation_jobs
               (id,created_at,source_file_name,source_sha256,model_name,status,
                output_dir,stems_json,log_text,separation_note,owner_user_id)
               VALUES ('mine-job','t','mine.mp3','a','htdemucs','completed',
                       '/tmp/mine','{}','','note','u1')"""
        )
        connection.execute(
            """INSERT INTO source_separation_jobs
               (id,created_at,source_file_name,source_sha256,model_name,status,
                output_dir,stems_json,log_text,separation_note,owner_user_id)
               VALUES ('other-job','t','other.mp3','b','htdemucs','completed',
                       '/tmp/other','{}','','note','u2')"""
        )
    response = client.get("/api/source-separation/jobs")
    assert response.status_code == 200
    assert [item["job_id"] for item in response.json()] == ["mine-job"]
