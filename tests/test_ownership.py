import sqlite3

import pytest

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
