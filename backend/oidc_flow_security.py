"""Security primitives for the Google OIDC authorization-code flow.

These functions generate and validate state, nonce and PKCE values. They do
not store login attempts, construct redirect URLs, exchange authorization
codes, or create sessions. The caller must persist the returned values in a
short-lived server-side login-attempt record and consume that record once.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from dataclasses import dataclass


class OIDCFlowSecurityError(ValueError):
    """Raised for invalid OIDC flow security inputs."""


@dataclass(frozen=True)
class OIDCLoginChallenge:
    state: str
    nonce: str
    code_verifier: str
    code_challenge: str
    code_challenge_method: str = "S256"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def create_oidc_login_challenge() -> OIDCLoginChallenge:
    """Create high-entropy state, nonce and an RFC 7636 S256 PKCE pair."""
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return OIDCLoginChallenge(
        state=state,
        nonce=nonce,
        code_verifier=verifier,
        code_challenge=challenge,
    )


def verify_oidc_state(received_state: str, expected_state: str) -> bool:
    """Constant-time compare callback state with the one-time server value."""
    if not isinstance(received_state, str) or not received_state:
        return False
    if not isinstance(expected_state, str) or not expected_state:
        return False
    return hmac.compare_digest(received_state, expected_state)


def verify_pkce_verifier(code_verifier: str, expected_challenge: str) -> bool:
    """Verify an S256 PKCE verifier against the challenge stored at login start."""
    if not isinstance(code_verifier, str) or not code_verifier:
        return False
    if not isinstance(expected_challenge, str) or not expected_challenge:
        return False
    try:
        encoded = code_verifier.encode("ascii")
        expected = expected_challenge.encode("ascii")
    except UnicodeEncodeError:
        return False
    actual = _b64url(hashlib.sha256(encoded).digest()).encode("ascii")
    return hmac.compare_digest(actual, expected)
