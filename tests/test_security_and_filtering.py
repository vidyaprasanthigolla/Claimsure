from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import rate_limiter
from app.models import Claim, ClaimType, CustomerPolicy, Policy, PolicyCategory, User
from tests.conftest import make_auth_headers


def test_health_endpoints_and_request_id_headers(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert "X-Request-ID" in resp.headers
    assert "X-Process-Time-Ms" in resp.headers

    v1_resp = client.get("/api/v1/health")
    assert v1_resp.status_code == 200
    assert v1_resp.json()["api_version"] == "v1"


def test_configurable_eligibility_rules_min_days_and_require_documents(
    client: TestClient,
    db_session: Session,
    customer_user: User,
) -> None:
    policy = Policy(
        policy_code="HOME-STRICT-01",
        name="Strict Home Policy",
        category=PolicyCategory.HOME,
        coverage_limit=Decimal("50000.00"),
        deductible_amount=Decimal("1000.00"),
        premium_amount=Decimal("1500.00"),
        duration_days=365,
        allowed_claim_types=[ClaimType.PROPERTY_DAMAGE.value],
        eligibility_rules={
            "min_days_active": 30,
            "max_claims_per_policy": 2,
            "require_documents": True,
        },
        is_active=True,
    )
    db_session.add(policy)
    db_session.flush()

    today = date.today()
    cp = CustomerPolicy(
        policy_number="POL-STRICT-001",
        customer_id=customer_user.id,
        policy_id=policy.id,
        start_date=today - timedelta(days=10),
        expiry_date=today + timedelta(days=355),
    )
    db_session.add(cp)
    db_session.commit()

    # Incident happened only 5 days after policy start (< 30) and has no documents
    resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(customer_user),
        json={
            "customer_policy_id": cp.id,
            "claim_type": "PROPERTY_DAMAGE",
            "claimed_amount": "2000.00",
            "incident_date": (today - timedelta(days=5)).isoformat(),
            "description": "Storm damage to roof shingles during waiting period.",
            "submit_immediately": True,
        },
    )
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    assert any("30 days" in msg for msg in details)
    assert any("supporting document" in msg.lower() for msg in details)


def test_claim_filtering_sorting_pagination_and_cancel(
    client: TestClient,
    customer_user: User,
    submitted_claim: Claim,
) -> None:
    headers = make_auth_headers(customer_user)

    list_resp = client.get(
        "/api/v1/claims?status=SUBMITTED&sort_by=claimed_amount&sort_order=desc&page=1&page_size=10",
        headers=headers,
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["meta"]["total_items"] == 1

    cancel_resp = client.post(
        f"/api/v1/claims/{submitted_claim.id}/cancel",
        headers=headers,
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "CANCELLED"


def test_rate_limiter_returns_429_when_limit_exceeded(client: TestClient) -> None:
    original_limit = rate_limiter.limit
    rate_limiter.limit = 2
    rate_limiter._hits.clear()
    try:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200
        blocked = client.get("/health")
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    finally:
        rate_limiter.limit = original_limit
        rate_limiter._hits.clear()
