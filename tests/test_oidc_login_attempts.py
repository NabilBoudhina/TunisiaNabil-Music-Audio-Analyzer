import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.fernet import Fernet

from backend.migrations.v1_7_1_oidc_login_attempts import upgrade
from backend.oidc_login_attempts import (
    OIDCLoginAttemptError,
    consume_login_attempt,
    create_login_attempt,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    upgrade(connection)
    yield connection
    connection.close()


@pytest.fixture
def key():
    return Fernet.generate_key()


def test_attempt_persists_hashes_and_encrypted_secrets(db, key):
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    attempt = create_login_attempt(db, key, now=now)
    row = db.execute(
        """SELECT state_hash, nonce_hash, nonce_ciphertext, code_verifier_ciphertext
           FROM oidc_login_attempts WHERE id=?""",
        (attempt["attempt_id"],),
    ).fetchone()
    assert row[0] != attempt["state"]
    assert row[1] != attempt["nonce"]
    assert attempt["nonce"].encode("ascii") not in row[2]
    assert attempt["code_challenge"].encode("ascii") not in row[3]


def test_valid_attempt_returns_nonce_and_verifier_once(db, key):
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    attempt = create_login_attempt(db, key, now=now)
    consumed = consume_login_attempt(
        db, key, received_state=attempt["state"], now=now + timedelta(seconds=5),
    )
    assert consumed is not None
    assert consumed["nonce"] == attempt["nonce"]
    assert len(consumed["code_verifier"]) == 43
    assert consume_login_attempt(
        db, key, received_state=attempt["state"], now=now + timedelta(seconds=6),
    ) is None


def test_wrong_state_does_not_consume_attempt(db, key):
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    attempt = create_login_attempt(db, key, now=now)
    assert consume_login_attempt(
        db, key, received_state="wrong", now=now,
    ) is None
    assert consume_login_attempt(
        db, key, received_state=attempt["state"], now=now,
    ) is not None


def test_expired_attempt_cannot_be_consumed(db, key):
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    attempt = create_login_attempt(db, key, now=now, ttl_seconds=30)
    assert consume_login_attempt(
        db, key, received_state=attempt["state"],
        now=now + timedelta(seconds=30),
    ) is None


def test_attempt_ttl_and_encryption_key_are_validated(db):
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    with pytest.raises(OIDCLoginAttemptError):
        create_login_attempt(db, b"bad-key", now=now)
    with pytest.raises(OIDCLoginAttemptError):
        create_login_attempt(db, Fernet.generate_key(), now=now, ttl_seconds=10)
    with pytest.raises(OIDCLoginAttemptError):
        create_login_attempt(db, Fernet.generate_key(), now=datetime(2026, 12, 12))


def test_migration_is_idempotent(db):
    result = upgrade(db)
    assert result["already_applied"] is True
