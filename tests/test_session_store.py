import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from backend.migrations.v1_7_0_google_identity import upgrade
from backend.session_store import (
    SessionStoreError,
    create_session,
    get_active_session,
    revoke_session,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys=ON")
    upgrade(connection)
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    connection.execute(
        """INSERT INTO users
           (id, oidc_issuer, google_sub, email, email_verified, display_name,
            status, created_at, updated_at)
           VALUES ('u1', 'https://accounts.google.com', 'sub-1',
                   'one@example.test', 1, 'User One', 'active', ?, ?)""",
        (now.isoformat(), now.isoformat()),
    )
    connection.execute(
        """INSERT INTO users
           (id, oidc_issuer, google_sub, email, email_verified, display_name,
            status, created_at, updated_at)
           VALUES ('u2', 'https://accounts.google.com', 'sub-2',
                   'two@example.test', 1, 'User Two', 'active', ?, ?)""",
        (now.isoformat(), now.isoformat()),
    )
    yield connection, now
    connection.close()


def test_create_and_resolve_session_stores_only_hash(db):
    connection, now = db
    issued = create_session(connection, "u1", now=now, ttl_seconds=3600)
    row = connection.execute(
        "SELECT user_id, session_token_hash FROM user_sessions WHERE id=?",
        (issued["session_id"],),
    ).fetchone()
    assert row[0] == "u1"
    assert row[1] != issued["token"]
    assert len(row[1]) == 64

    resolved = get_active_session(connection, issued["token"], now=now + timedelta(minutes=1))
    assert resolved == {
        "session_id": issued["session_id"],
        "user_id": "u1",
        "expires_at": issued["expires_at"],
        "email": "one@example.test",
        "display_name": "User One",
    }
    assert "token" not in resolved
    assert "session_token_hash" not in resolved


def test_session_expires_at_boundary(db):
    connection, now = db
    issued = create_session(connection, "u1", now=now, ttl_seconds=60)
    assert get_active_session(connection, issued["token"], now=now + timedelta(seconds=59))
    assert get_active_session(connection, issued["token"], now=now + timedelta(seconds=60)) is None


def test_revoked_session_cannot_be_reused(db):
    connection, now = db
    issued = create_session(connection, "u1", now=now)
    assert revoke_session(connection, issued["token"], now=now + timedelta(minutes=1)) is True
    assert revoke_session(connection, issued["token"], now=now + timedelta(minutes=2)) is False
    assert get_active_session(connection, issued["token"], now=now + timedelta(minutes=2)) is None


def test_sessions_are_isolated_between_users(db):
    connection, now = db
    first = create_session(connection, "u1", now=now)
    second = create_session(connection, "u2", now=now)
    first_user = get_active_session(connection, first["token"], now=now)
    second_user = get_active_session(connection, second["token"], now=now)
    assert first_user["user_id"] == "u1"
    assert second_user["user_id"] == "u2"
    assert first_user["session_id"] != second_user["session_id"]


def test_disabled_or_missing_users_cannot_receive_sessions(db):
    connection, now = db
    connection.execute("UPDATE users SET status='disabled' WHERE id='u2'")
    with pytest.raises(SessionStoreError):
        create_session(connection, "u2", now=now)
    with pytest.raises(SessionStoreError):
        create_session(connection, "missing", now=now)


def test_disabled_user_sessions_stop_authenticating(db):
    connection, now = db
    issued = create_session(connection, "u1", now=now)
    connection.execute("UPDATE users SET status='disabled' WHERE id='u1'")
    assert get_active_session(connection, issued["token"], now=now) is None


def test_invalid_time_and_ttl_are_rejected(db):
    connection, now = db
    with pytest.raises(SessionStoreError):
        create_session(connection, "u1", now=datetime(2026, 12, 12))
    with pytest.raises(SessionStoreError):
        create_session(connection, "u1", now=now, ttl_seconds=True)
    assert get_active_session(connection, "", now=now) is None
