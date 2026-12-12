"""Google OIDC browser login endpoints for TNMAA.

The router is inert until all required secrets are configured and the identity
migrations have been applied. It does not grant access to legacy analyses.
"""
from __future__ import annotations

import json
import os
import secrets
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from core.config import DATABASE_PATH
from core.database import SQLiteDatabase
from backend.google_identity import GoogleIdentityError, verify_google_identity_token
from backend.migrations.v1_7_1_oidc_login_attempts import upgrade as upgrade_oidc_attempts
from backend.oidc_login_attempts import (
    OIDCLoginAttemptError,
    consume_login_attempt,
    create_login_attempt,
)
from backend.session_security import (
    DEFAULT_SESSION_TTL_SECONDS,
    SESSION_COOKIE_NAME,
    cleared_session_cookie_options,
    session_cookie_options,
)
from backend.session_store import (
    SessionStoreError,
    create_session,
    get_active_session,
    revoke_session,
)
from backend.user_store import UserStoreError, get_or_create_user

router = APIRouter(prefix="/api/auth", tags=["authentication"])
GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


def _settings() -> dict[str, str]:
    names = (
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "GOOGLE_REDIRECT_URI",
        "TNMAA_OIDC_ENCRYPTION_KEY",
    )
    values = {name: os.environ.get(name, "").strip() for name in names}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    redirect = urllib.parse.urlsplit(values["GOOGLE_REDIRECT_URI"])
    if redirect.scheme != "https" and redirect.hostname not in {"localhost", "127.0.0.1"}:
        raise HTTPException(status_code=503, detail="Google callback must use HTTPS")
    if redirect.username or redirect.password or not redirect.netloc:
        raise HTTPException(status_code=503, detail="Invalid Google callback configuration")
    return values


def _connection():
    return SQLiteDatabase(DATABASE_PATH).connect()


def _require_schema(connection) -> None:
    required = {"users", "user_sessions", "audit_events", "oidc_login_attempts"}
    present = {
        row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    if not required.issubset(present):
        raise HTTPException(
            status_code=503,
            detail="Identity migrations are not installed; sign-in is disabled",
        )


def _exchange_code(code: str, settings: dict[str, str], verifier: str) -> dict[str, Any]:
    payload = urllib.parse.urlencode({
        "code": code,
        "client_id": settings["GOOGLE_CLIENT_ID"],
        "client_secret": settings["GOOGLE_CLIENT_SECRET"],
        "redirect_uri": settings["GOOGLE_REDIRECT_URI"],
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    }).encode("ascii")
    request = urllib.request.Request(
        GOOGLE_TOKEN_URL,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as result:
            body = json.loads(result.read(65536).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Google token exchange failed") from exc
    if not isinstance(body, dict) or not isinstance(body.get("id_token"), str):
        raise HTTPException(status_code=401, detail="Google did not return an identity token")
    return body


def _csrf_cookie(response: Response, token: str, *, max_age: int) -> None:
    response.set_cookie(
        key="tnmaa_csrf",
        value=token,
        httponly=False,
        secure=True,
        samesite="strict",
        path="/",
        max_age=max_age,
    )


def _validate_csrf(request: Request) -> None:
    cookie = request.cookies.get("tnmaa_csrf", "")
    header = request.headers.get("x-csrf-token", "")
    origin = request.headers.get("origin", "")
    if not cookie or not header or not secrets.compare_digest(cookie, header):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    if origin:
        parsed = urllib.parse.urlsplit(origin)
        if parsed.scheme != "https" or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
            raise HTTPException(status_code=403, detail="Invalid request origin")


def resolve_current_user(request: Request) -> dict[str, Any]:
    token = request.cookies.get(SESSION_COOKIE_NAME, "")
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    connection = _connection()
    try:
        _require_schema(connection)
        session = get_active_session(connection, token)
        connection.commit()
    finally:
        connection.close()
    if session is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return session


@router.get("/google/start")
def google_login_start():
    settings = _settings()
    connection = _connection()
    try:
        _require_schema(connection)
        attempt = create_login_attempt(connection, settings["TNMAA_OIDC_ENCRYPTION_KEY"])
        connection.commit()
    except (OIDCLoginAttemptError, Exception) as exc:
        connection.rollback()
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(status_code=503, detail="Unable to start secure Google sign-in") from exc
    finally:
        connection.close()

    query = urllib.parse.urlencode({
        "client_id": settings["GOOGLE_CLIENT_ID"],
        "redirect_uri": settings["GOOGLE_REDIRECT_URI"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": attempt["state"],
        "nonce": attempt["nonce"],
        "code_challenge": attempt["code_challenge"],
        "code_challenge_method": "S256",
        "prompt": "select_account",
    })
    return RedirectResponse(f"{GOOGLE_AUTHORIZE_URL}?{query}", status_code=302)


@router.get("/google/callback")
def google_login_callback(code: str = "", state: str = "", error: str = ""):
    if error:
        raise HTTPException(status_code=401, detail="Google sign-in was not completed")
    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing authorization response")
    settings = _settings()
    connection = _connection()
    try:
        _require_schema(connection)
        attempt = consume_login_attempt(
            connection,
            settings["TNMAA_OIDC_ENCRYPTION_KEY"],
            received_state=state,
        )
        connection.commit()
    except Exception as exc:
        connection.rollback()
        raise HTTPException(status_code=503, detail="Unable to validate sign-in attempt") from exc
    finally:
        connection.close()
    if attempt is None:
        raise HTTPException(status_code=401, detail="Invalid or expired sign-in attempt")

    tokens = _exchange_code(code, settings, attempt["code_verifier"])
    try:
        claims = verify_google_identity_token(
            tokens["id_token"],
            client_id=settings["GOOGLE_CLIENT_ID"],
            expected_nonce=attempt["nonce"],
        )
    except GoogleIdentityError as exc:
        raise HTTPException(status_code=401, detail="Google identity verification failed") from exc

    connection = _connection()
    try:
        _require_schema(connection)
        user = get_or_create_user(connection, claims)
        if user["status"] != "active":
            connection.rollback()
            raise HTTPException(status_code=403, detail="This account is disabled")
        issued = create_session(connection, user["user_id"])
        connection.commit()
    except (UserStoreError, SessionStoreError) as exc:
        connection.rollback()
        raise HTTPException(status_code=401, detail="Unable to create user session") from exc
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    response = RedirectResponse("/", status_code=303)
    response.set_cookie(value=issued["token"], **session_cookie_options())
    _csrf_cookie(response, secrets.token_urlsafe(32), max_age=DEFAULT_SESSION_TTL_SECONDS)
    return response


@router.get("/me")
def current_user(request: Request):
    session = resolve_current_user(request)
    return {
        "authenticated": True,
        "user": {
            "id": session["user_id"],
            "email": session["email"],
            "display_name": session["display_name"],
        },
        "expires_at": session["expires_at"],
    }


@router.post("/logout")
def logout(request: Request):
    _validate_csrf(request)
    token = request.cookies.get(SESSION_COOKIE_NAME, "")
    if token:
        connection = _connection()
        try:
            _require_schema(connection)
            revoke_session(connection, token)
            connection.commit()
        finally:
            connection.close()
    response = Response(status_code=204)
    response.delete_cookie(**cleared_session_cookie_options())
    response.delete_cookie(
        key="tnmaa_csrf", path="/", secure=True, httponly=False, samesite="strict"
    )
    return response
