from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import (
    Claim,
    CustomerPolicy,
    CustomerPolicyStatus,
    Policy,
    User,
)
from tests.conftest import make_auth_headers


def test_submit_claim_success_and_does_not_auto_approve(
    client: TestClient, customer_user: User, customer_policy: CustomerPolicy
) -> None:
    resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(customer_user),
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": "MEDICAL",
            "claimed_amount": "1200.50",
            "incident_date": (date.today() - timedelta(days=1)).isoformat(),
            "description": "Hospital consultation and diagnostic lab work.",
            "submit_immediately": True,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "SUBMITTED"
    assert data["eligibility_passed"] is True
    assert data["approved_amount"] is None


def test_draft_claim_can_be_updated_and_submitted(
    client: TestClient, customer_user: User, customer_policy: CustomerPolicy
) -> None:
    headers = make_auth_headers(customer_user)
    draft_resp = client.post(
        "/api/v1/claims",
        headers=headers,
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": "ACCIDENT",
            "claimed_amount": "800.00",
            "incident_date": date.today().isoformat(),
            "description": "Minor bicycle fall injury draft description.",
            "submit_immediately": False,
        },
    )
    assert draft_resp.status_code == 201
    claim_id = draft_resp.json()["id"]
    assert draft_resp.json()["status"] == "DRAFT"

    upd_resp = client.patch(
        f"/api/v1/claims/{claim_id}",
        headers=headers,
        json={"claimed_amount": "950.00"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["claimed_amount"] == "950.00"

    sub_resp = client.post(f"/api/v1/claims/{claim_id}/submit", headers=headers)
    assert sub_resp.status_code == 200
    assert sub_resp.json()["status"] == "SUBMITTED"


def test_claim_eligibility_rejects_expired_other_owner_negative_and_over_limit(
    client: TestClient,
    db_session: Session,
    customer_user: User,
    other_customer_user: User,
    customer_policy: CustomerPolicy,
) -> None:
    # Negative amount -> 422
    neg_resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(customer_user),
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": "MEDICAL",
            "claimed_amount": "-50.00",
            "incident_date": date.today().isoformat(),
            "description": "Invalid negative claim amount submission.",
        },
    )
    assert neg_resp.status_code == 422

    # Policy belonging to another customer -> 403
    other_resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(other_customer_user),
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": "MEDICAL",
            "claimed_amount": "500.00",
            "incident_date": date.today().isoformat(),
            "description": "Attempting claim on another customer policy.",
        },
    )
    assert other_resp.status_code == 403

    # Exceeds coverage limit (10,000.00) -> 400
    over_resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(customer_user),
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": "MEDICAL",
            "claimed_amount": "25000.00",
            "incident_date": date.today().isoformat(),
            "description": "Claim amount exceeds configured coverage limit.",
        },
    )
    assert over_resp.status_code == 400
    assert over_resp.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"

    # Expired customer policy -> 400
    customer_policy.status = CustomerPolicyStatus.EXPIRED
    db_session.commit()
    exp_resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(customer_user),
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": "MEDICAL",
            "claimed_amount": "500.00",
            "incident_date": date.today().isoformat(),
            "description": "Claim submitted against an expired policy.",
        },
    )
    assert exp_resp.status_code == 400


def test_duplicate_claim_submission_returns_conflict(
    client: TestClient,
    customer_user: User,
    customer_policy: CustomerPolicy,
    submitted_claim: Claim,
) -> None:
    resp = client.post(
        "/api/v1/claims",
        headers=make_auth_headers(customer_user),
        json={
            "customer_policy_id": customer_policy.id,
            "claim_type": submitted_claim.claim_type.value,
            "claimed_amount": str(submitted_claim.claimed_amount),
            "incident_date": submitted_claim.incident_date.isoformat(),
            "description": "Exact duplicate claim for same incident and amount.",
        },
    )
    assert resp.status_code == 409


def test_full_review_additional_info_resubmit_and_approval_workflow(
    client: TestClient,
    admin_user: User,
    reviewer_user: User,
    customer_user: User,
    submitted_claim: Claim,
) -> None:
    # Assign to reviewer
    assign_resp = client.post(
        "/api/v1/assignments",
        headers=make_auth_headers(admin_user),
        json={
            "claim_id": submitted_claim.id,
            "reviewer_id": reviewer_user.id,
            "notes": "Initial review assignment",
        },
    )
    assert assign_resp.status_code == 201

    # Customer cannot approve own claim
    cust_approve = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(customer_user),
        json={"decision": "APPROVED"},
    )
    assert cust_approve.status_code == 403

    # Reviewer requests additional information
    info_resp = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(reviewer_user),
        json={
            "decision": "ADDITIONAL_INFO_REQUIRED",
            "reviewer_notes": "Please upload itemized hospital receipt.",
        },
    )
    assert info_resp.status_code == 200
    assert info_resp.json()["status"] == "ADDITIONAL_INFO_REQUIRED"

    # Customer resubmits
    resubmit_resp = client.post(
        f"/api/v1/claims/{submitted_claim.id}/resubmit",
        headers=make_auth_headers(customer_user),
        json={"comment": "Added itemized receipt details."},
    )
    assert resubmit_resp.status_code == 200
    assert resubmit_resp.json()["status"] == "RESUBMITTED"

    # Reviewer approves
    approve_resp = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(reviewer_user),
        json={
            "decision": "APPROVED",
            "approved_amount": "1400.00",
            "reviewer_notes": "Verified and approved.",
        },
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "APPROVED"
    assert approve_resp.json()["approved_amount"] == "1400.00"

    # Invalid transition from APPROVED -> REJECTED
    invalid_trans = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(reviewer_user),
        json={"decision": "REJECTED", "rejection_reason": "Too late"},
    )
    assert invalid_trans.status_code == 400

    # History recorded all steps
    hist_resp = client.get(
        f"/api/v1/claims/{submitted_claim.id}/history",
        headers=make_auth_headers(customer_user),
    )
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) >= 4


def test_rejection_requires_reason_and_reconsideration_workflow(
    client: TestClient,
    admin_user: User,
    reviewer_user: User,
    submitted_claim: Claim,
) -> None:
    client.post(
        "/api/v1/assignments",
        headers=make_auth_headers(admin_user),
        json={"claim_id": submitted_claim.id, "reviewer_id": reviewer_user.id},
    )

    missing_reason = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(reviewer_user),
        json={"decision": "REJECTED"},
    )
    assert missing_reason.status_code == 422

    reject_resp = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(reviewer_user),
        json={
            "decision": "REJECTED",
            "rejection_reason": "Missing required invoice proof.",
        },
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "REJECTED"

    # Cannot approve directly from REJECTED
    direct_approve = client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(admin_user),
        json={"decision": "APPROVED"},
    )
    assert direct_approve.status_code == 400

    # Explicit reconsideration by Admin reopens claim
    reconsider = client.post(
        f"/api/v1/claims/{submitted_claim.id}/reconsider",
        headers=make_auth_headers(admin_user),
        json={"reason": "Customer provided missing invoice via appeal."},
    )
    assert reconsider.status_code == 200
    assert reconsider.json()["status"] == "UNDER_REVIEW"
