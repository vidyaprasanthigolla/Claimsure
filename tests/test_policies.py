from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
import pytest

from app.models import CustomerPolicy, Policy, User
from tests.conftest import make_auth_headers


def test_admin_create_retrieve_update_and_toggle_policy(
    client: TestClient, admin_user: User, customer_user: User
) -> None:
    admin_headers = make_auth_headers(admin_user)
    create_resp = client.post(
        "/api/v1/policies",
        headers=admin_headers,
        json={
            "policy_code": "auto-basic-01",
            "name": "Auto Basic Coverage",
            "category": "AUTO",
            "description": "Basic auto accident protection.",
            "coverage_limit": "25000.00",
            "deductible_amount": "500.00",
            "premium_amount": "900.00",
            "duration_days": 365,
            "allowed_claim_types": ["ACCIDENT", "THEFT"],
            "eligibility_rules": {"min_days_active": 0, "require_documents": False},
        },
    )
    assert create_resp.status_code == 201
    policy = create_resp.json()
    assert policy["policy_code"] == "AUTO-BASIC-01"

    get_resp = client.get(
        f"/api/v1/policies/{policy['id']}", headers=make_auth_headers(customer_user)
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Auto Basic Coverage"

    upd_resp = client.patch(
        f"/api/v1/policies/{policy['id']}",
        headers=admin_headers,
        json={"coverage_limit": "30000.00"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["coverage_limit"] == "30000.00"

    status_resp = client.patch(
        f"/api/v1/policies/{policy['id']}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["is_active"] is False


@pytest.mark.parametrize(
    "coverage,deductible",
    [
        ("-100.00", "0.00"),
        ("0.00", "0.00"),
        ("500.00", "500.00"),
        ("500.00", "700.00"),
    ],
)
def test_invalid_policy_amounts_rejected(
    client: TestClient, admin_user: User, coverage: str, deductible: str
) -> None:
    resp = client.post(
        "/api/v1/policies",
        headers=make_auth_headers(admin_user),
        json={
            "policy_code": "INVALID-AMT",
            "name": "Invalid Policy",
            "category": "HEALTH",
            "coverage_limit": coverage,
            "deductible_amount": deductible,
            "premium_amount": "200.00",
        },
    )
    assert resp.status_code == 422


def test_invalid_customer_policy_dates_rejected(
    client: TestClient, admin_user: User, customer_user: User, sample_policy: Policy
) -> None:
    today = date.today()
    resp = client.post(
        "/api/v1/customer-policies",
        headers=make_auth_headers(admin_user),
        json={
            "customer_id": customer_user.id,
            "policy_id": sample_policy.id,
            "start_date": today.isoformat(),
            "expiry_date": (today - timedelta(days=1)).isoformat(),
        },
    )
    assert resp.status_code == 422


def test_customer_only_sees_own_customer_policies(
    client: TestClient,
    customer_user: User,
    other_customer_user: User,
    customer_policy: CustomerPolicy,
) -> None:
    own_resp = client.get(
        "/api/v1/customer-policies", headers=make_auth_headers(customer_user)
    )
    assert own_resp.status_code == 200
    assert own_resp.json()["meta"]["total_items"] == 1

    other_resp = client.get(
        "/api/v1/customer-policies", headers=make_auth_headers(other_customer_user)
    )
    assert other_resp.status_code == 200
    assert other_resp.json()["meta"]["total_items"] == 0

    forbidden = client.get(
        f"/api/v1/customer-policies/{customer_policy.id}",
        headers=make_auth_headers(other_customer_user),
    )
    assert forbidden.status_code == 403
