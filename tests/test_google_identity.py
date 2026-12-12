import pytest

from backend import google_identity


def valid_claims(**overrides):
    claims = {
        "iss": "https://accounts.google.com",
        "sub": "google-subject-123",
        "aud": "tnmaa-client-id",
        "email": "researcher@example.com",
        "email_verified": True,
        "nonce": "server-generated-nonce",
        "name": "TNMAA Researcher",
        "picture": "https://example.com/avatar.png",
    }
    claims.update(overrides)
    return claims


def test_valid_google_identity_returns_minimal_trusted_profile(monkeypatch):
    monkeypatch.setattr(
        google_identity.id_token,
        "verify_oauth2_token",
        lambda token, request, audience: valid_claims(),
    )
    profile = google_identity.verify_google_identity_token(
        "signed-token",
        client_id="tnmaa-client-id",
        expected_nonce="server-generated-nonce",
    )
    assert profile == {
        "oidc_issuer": "https://accounts.google.com",
        "google_sub": "google-subject-123",
        "email": "researcher@example.com",
        "email_verified": True,
        "display_name": "TNMAA Researcher",
        "picture": "https://example.com/avatar.png",
    }


@pytest.mark.parametrize(
    "claims",
    [
        {"iss": "https://attacker.example"},
        {"sub": ""},
        {"nonce": "replayed-or-wrong"},
        {"email_verified": False},
        {"email": ""},
    ],
)
def test_rejects_untrusted_or_incomplete_claims(monkeypatch, claims):
    monkeypatch.setattr(
        google_identity.id_token,
        "verify_oauth2_token",
        lambda token, request, audience: valid_claims(**claims),
    )
    with pytest.raises(google_identity.GoogleIdentityError):
        google_identity.verify_google_identity_token(
            "signed-token",
            client_id="tnmaa-client-id",
            expected_nonce="server-generated-nonce",
        )


def test_rejects_missing_configuration_and_token():
    with pytest.raises(google_identity.GoogleIdentityError):
        google_identity.verify_google_identity_token(
            "", client_id="tnmaa-client-id", expected_nonce="nonce"
        )
    with pytest.raises(google_identity.GoogleIdentityError):
        google_identity.verify_google_identity_token(
            "token", client_id="", expected_nonce="nonce"
        )
    with pytest.raises(google_identity.GoogleIdentityError):
        google_identity.verify_google_identity_token(
            "token", client_id="tnmaa-client-id", expected_nonce=""
        )


def test_wraps_signature_or_audience_verification_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError("invalid signature or audience")

    monkeypatch.setattr(google_identity.id_token, "verify_oauth2_token", fail)
    with pytest.raises(google_identity.GoogleIdentityError):
        google_identity.verify_google_identity_token(
            "signed-token",
            client_id="tnmaa-client-id",
            expected_nonce="server-generated-nonce",
        )
