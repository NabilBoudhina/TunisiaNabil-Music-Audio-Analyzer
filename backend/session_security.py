"""Framework-independent primitives for secure TNMAA browser sessions.

These helpers do not create database records, issue cookies, or authenticate
requests. Callers must persist only token digests and enforce session ownership,
expiry, revocation, CSRF protections, and HTTPS at the application boundary.
"""
from __future__ import annotations

import hashlib
import secrets


DEFAULT_SESSION_TTL_SECONDS = 60 * 60 * 24 * 7
SESSION_COOKIE_NAME = "tnmaa_session"


class SessionSecurityError(ValueError):
    """Raised for invalid session-security configuration or token input."""


def generate_session_token() -> str:
    """Return a cryptographically random opaque bearer token."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    """Return a SHA-256 hex digest suitable for database lookup.

    Raw tokens must never be persisted or logged. The token has high entropy,
    so a fast cryptographic digest is appropriate; this is not password hashing.
    """
    if not isinstance(token, str) or not token:
        raise SessionSecurityError("Session token is required")
    try:
        encoded = token.encode("ascii")
    except UnicodeEncodeError as exc:
        raise SessionSecurityError("Session token must be ASCII") from exc
    return hashlib.sha256(encoded).hexdigest()


def session_cookie_options(*, max_age: int = DEFAULT_SESSION_TTL_SECONDS) -> dict:
    """Return restrictive cookie attributes; production cookies require HTTPS."""
    if isinstance(max_age, bool) or not isinstance(max_age, int) or max_age <= 0:
        raise SessionSecurityError("Session cookie max_age must be a positive integer")
    return {
        "key": SESSION_COOKIE_NAME,
        "httponly": True,
        "secure": True,
        "samesite": "lax",
        "path": "/",
        "max_age": max_age,
    }


def cleared_session_cookie_options() -> dict:
    """Return matching cookie attributes for clearing a session cookie."""
    return {
        "key": SESSION_COOKIE_NAME,
        "httponly": True,
        "secure": True,
        "samesite": "lax",
        "path": "/",
        "max_age": 0,
    }
