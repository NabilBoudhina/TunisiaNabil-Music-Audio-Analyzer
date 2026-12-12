import json
from pathlib import Path


CATALOGUE_PATH = Path(__file__).resolve().parents[1] / "config" / "tnmaa_plans_v1_6_0.json"


def load_catalogue():
    return json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))


def test_v160_catalogue_keeps_billing_disabled_until_safety_gates_pass():
    catalogue = load_catalogue()

    assert catalogue["release_line"] == "1.6.0"
    assert catalogue["catalogue_status"] == "approved_pricing_pending_implementation"
    assert catalogue["billing_enabled"] is False
    assert catalogue["payment_provider"] is None
    assert catalogue["safety_gates"]["production_billing_allowed"] is False
    assert catalogue["safety_gates"]["require_authenticated_accounts"] is True
    assert catalogue["safety_gates"]["require_owner_scoped_authorization"] is True
    assert catalogue["safety_gates"]["require_verified_payment_webhooks"] is True
    assert catalogue["safety_gates"]["require_two_user_isolation_tests"] is True


def test_v160_approved_student_and_professional_prices_are_consistent():
    plans = {plan["id"]: plan for plan in load_catalogue()["plans"]}

    assert plans["trial"]["prices"] == {
        "USD": {"monthly": 0, "annual": 0},
        "EUR": {"monthly": 0, "annual": 0},
    }
    assert plans["student"]["prices"] == {
        "USD": {"monthly": 4.99, "annual": 49.99},
        "EUR": {"monthly": 4.49, "annual": 44.99},
    }
    assert plans["professional"]["prices"] == {
        "USD": {"monthly": 15.99, "annual": 159.99},
        "EUR": {"monthly": 14.99, "annual": 149.99},
    }


def test_v160_proposed_quotas_are_not_misrepresented_as_active_entitlements():
    plans = {plan["id"]: plan for plan in load_catalogue()["plans"]}

    assert plans["trial"]["proposed_quotas"]["analyses_per_trial"] == 3
    assert plans["student"]["proposed_quotas"]["analyses_per_billing_month"] == 30
    assert plans["professional"]["proposed_quotas"]["analyses_per_billing_month"] == 120
    assert all(plan["entitlements_status"] == "not_enforced" for plan in plans.values())
