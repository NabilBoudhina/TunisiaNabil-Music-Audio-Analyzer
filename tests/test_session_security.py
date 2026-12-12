import hashlib

import pytest

from backend.session_security import (
    DEFAULT_SESSION_TTL_SECONDS,
    SESSION_COOKIE_NAME,
    SessionSecurityError,
    cleared_session_cookie_options,
    generate_session_token,
    hash_session_token,
    session_cookie_options,
)


def test_session_tokens_are_random_opaque_and_not_persisted_as_digest():
    first = generate_session_token()
    second = generate_session_token()
    assert isinstance(first, str) and len(first) >= 40
    assert first != second
    assert hash_session_token(first) == hashlib.sha256(first.encode("ascii")).hexdigest()
    assert hash_session_token(first) != first


@pytest.mark.parametrize("token", ["", None, 123, "non-ascii-\u2603"])
def test_hash_rejects_invalid_tokens(token):
    with pytest.raises(SessionSecurityError):
        hash_session_token(token)


def test_cookie_options_are_restrictive_and_use_expected_ttl():
    options = session_cookie_options()
    assert options == {
        "key": SESSION_COOKIE_NAME,
        "httponly": True,
        "secure": True,
        "samesite": "lax",
        "path": "/",
        "max_age": DEFAULT_SESSION_TTL_SECONDS,
    }


@pytest.mark.parametrize("max_age", [0, -1, True, 1.5, "3600"])
def test_cookie_options_reject_invalid_lifetime(max_age):
    with pytest.raises(SessionSecurityError):
        session_cookie_options(max_age=max_age)


def test_clearing_cookie_uses_same_scope_and_security_attributes():
    options = cleared_session_cookie_options()
    assert options == {
        "key": SESSION_COOKIE_NAME,
        "httponly": True,
        "secure": True,
        "samesite": "lax",
        "path": "/",
        "max_age": 0,
    }
