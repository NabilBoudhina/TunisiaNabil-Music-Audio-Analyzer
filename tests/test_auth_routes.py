import sqlite3
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.auth_routes import router
from backend.migrations.v1_7_0_google_identity import upgrade
from backend.migrations.v1_7_1_oidc_login_attempts import upgrade as upgrade_attempts


def test_auth_routes_are_present_but_fail_closed_without_config(monkeypatch):
    for name in (
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "GOOGLE_REDIRECT_URI",
        "TNMAA_OIDC_ENCRYPTION_KEY",
    ):
        monkeypatch.delenv(name, raising=False)
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    response = client.get("/api/auth/google/start")
    assert response.status_code == 503


def test_csrf_rejects_missing_and_mismatched_tokens():
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    response = client.post("/api/auth/logout")
    assert response.status_code == 403
    client.cookies.set("tnmaa_csrf", "cookie-token")
    response = client.post("/api/auth/logout", headers={"X-CSRF-Token": "different-token"})
    assert response.status_code == 403


def test_identity_migrations_remain_explicit_and_separate():
    connection = sqlite3.connect(":memory:")
    upgrade(connection)
    upgrade_attempts(connection)
    tables = {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    assert {"users", "user_sessions", "oidc_login_attempts"} <= tables
    connection.close()
