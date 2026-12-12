import re

from backend.oidc_flow_security import (
    OIDCFlowSecurityError,
    create_oidc_login_challenge,
    verify_oidc_state,
    verify_pkce_verifier,
)


def test_login_challenge_has_independent_high_entropy_values():
    first = create_oidc_login_challenge()
    second = create_oidc_login_challenge()
    assert first.state != first.nonce
    assert first.state != second.state
    assert first.nonce != second.nonce
    assert len(first.state) >= 40
    assert len(first.nonce) >= 40
    assert first.code_challenge_method == "S256"
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", first.code_verifier)
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", first.code_challenge)


def test_pkce_verifier_matches_only_its_s256_challenge():
    challenge = create_oidc_login_challenge()
    assert verify_pkce_verifier(challenge.code_verifier, challenge.code_challenge)
    other = create_oidc_login_challenge()
    assert not verify_pkce_verifier(other.code_verifier, challenge.code_challenge)
    assert not verify_pkce_verifier("", challenge.code_challenge)
    assert not verify_pkce_verifier(challenge.code_verifier, "")


def test_state_verification_accepts_only_exact_expected_value():
    challenge = create_oidc_login_challenge()
    assert verify_oidc_state(challenge.state, challenge.state)
    assert not verify_oidc_state("attacker-state", challenge.state)
    assert not verify_oidc_state("", challenge.state)
    assert not verify_oidc_state(challenge.state, "")


def test_state_verification_handles_non_string_values_safely():
    assert not verify_oidc_state(None, "expected")
    assert not verify_oidc_state("received", None)
