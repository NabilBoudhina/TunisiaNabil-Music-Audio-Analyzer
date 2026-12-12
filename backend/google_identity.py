"""Fail-closed Google OpenID Connect ID-token validation helpers.

This module validates identity tokens only. It does not create sessions, persist
credentials, or authorize YouTube Analytics access.
"""
from __future__ import annotations

from typing import Any

from google.auth.transport.requests import Request
from google.oauth2 import id_token
from google.auth.exceptions import GoogleAuthError


GOOGLE_ISSUERS = frozenset({
    "https://accounts.google.com",
    "accounts.google.com",
})


class GoogleIdentityError(ValueError):
    """Raised when a Google identity token cannot be trusted."""


def verify_google_identity_token(
    encoded_token: str,
    *,
    client_id: str,
    expected_nonce: str,
) -> dict[str, Any]:
    """Verify signature, audience, issuer, expiry and nonce; return safe claims.

    The caller must generate/store expected_nonce server-side for the login
    attempt, compare state separately, and rotate/create a secure session only
    after this function succeeds. Never log encoded_token or raw claims.
    """
    if not isinstance(encoded_token, str) or not encoded_token.strip():
        raise GoogleIdentityError("Missing Google identity token")
    if not isinstance(client_id, str) or not client_id.strip():
        raise GoogleIdentityError("Google client ID is not configured")
    if not isinstance(expected_nonce, str) or not expected_nonce:
        raise GoogleIdentityError("Expected OIDC nonce is missing")

    try:
        claims = id_token.verify_oauth2_token(
            encoded_token.strip(),
            Request(),
            audience=client_id.strip(),
        )
    except (ValueError, GoogleAuthError) as exc:
        raise GoogleIdentityError("Google identity token verification failed") from exc

    issuer = claims.get("iss")
    if issuer not in GOOGLE_ISSUERS:
        raise GoogleIdentityError("Unexpected Google token issuer")

    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject.strip():
        raise GoogleIdentityError("Google token has no stable subject")

    if claims.get("nonce") != expected_nonce:
        raise GoogleIdentityError("Google OIDC nonce mismatch")

    email = claims.get("email")
    if not isinstance(email, str) or not email.strip():
        raise GoogleIdentityError("Google token has no email claim")

    email_verified = claims.get("email_verified")
    if email_verified is not True:
        raise GoogleIdentityError("Google email is not verified")

    return {
        "oidc_issuer": issuer,
        "google_sub": subject,
        "email": email.strip(),
        "email_verified": True,
        "display_name": str(claims.get("name") or "").strip(),
        "picture": str(claims.get("picture") or "").strip(),
    }
