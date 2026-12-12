import sqlite3
from datetime import datetime, timezone

import pytest

from backend.migrations.v1_7_0_google_identity import upgrade
from backend.user_store import UserStoreError, get_or_create_user


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    upgrade(connection)
    yield connection
    connection.close()


def claims(sub, email="artist@example.test", name="Artist"):
    return {
        "oidc_issuer": "https://accounts.google.com",
        "google_sub": sub,
        "email": email,
        "email_verified": True,
        "display_name": name,
    }


def test_create_user_uses_google_subject_and_audits(db):
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    result = get_or_create_user(db, claims("google-sub-1"), now=now)
    row = db.execute(
        "SELECT oidc_issuer, google_sub, email, status FROM users WHERE id=?",
        (result["user_id"],),
    ).fetchone()
    assert result["status"] == "active"
    assert row == ("https://accounts.google.com", "google-sub-1", "artist@example.test", "active")
    assert db.execute("SELECT action FROM audit_events").fetchone()[0] == "identity.user_created"


def test_existing_user_is_found_by_subject_not_email(db):
    first = get_or_create_user(db, claims("subject-1", "old@example.test"))
    second = get_or_create_user(db, claims("subject-1", "new@example.test", "New Name"))
    assert first["user_id"] == second["user_id"]
    row = db.execute("SELECT email, display_name FROM users WHERE id=?", (first["user_id"],)).fetchone()
    assert row == ("new@example.test", "New Name")
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_disabled_user_is_not_silently_reactivated(db):
    user = get_or_create_user(db, claims("subject-disabled"))
    db.execute("UPDATE users SET status='disabled' WHERE id=?", (user["user_id"],))
    again = get_or_create_user(db, claims("subject-disabled"))
    assert again == {"user_id": user["user_id"], "status": "disabled"}


@pytest.mark.parametrize("bad", [
    {},
    {"oidc_issuer": "https://evil.example", "google_sub": "s", "email": "a@b.c", "email_verified": True},
    {"oidc_issuer": "https://accounts.google.com", "google_sub": "", "email": "a@b.c", "email_verified": True},
    {"oidc_issuer": "https://accounts.google.com", "google_sub": "s", "email": "a@b.c", "email_verified": False},
])
def test_rejects_untrusted_or_incomplete_claims(db, bad):
    with pytest.raises(UserStoreError):
        get_or_create_user(db, bad)
