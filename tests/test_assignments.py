from __future__ import annotations

from fastapi.testclient import TestClient

from app.models import Claim, User
from tests.conftest import make_auth_headers


def test_assign_and_reassign_claim_tracks_history_and_reviewer_queue(
    client: TestClient,
    admin_user: User,
    reviewer_user: User,
    second_reviewer_user: User,
    submitted_claim: Claim,
) -> None:
    admin_headers = make_auth_headers(admin_user)

    first_assign = client.post(
        "/api/v1/assignments",
        headers=admin_headers,
        json={"claim_id": submitted_claim.id, "reviewer_id": reviewer_user.id},
    )
    assert first_assign.status_code == 201
    assert first_assign.json()["is_active"] is True

    reassign = client.post(
        "/api/v1/assignments",
        headers=admin_headers,
        json={
            "claim_id": submitted_claim.id,
            "reviewer_id": second_reviewer_user.id,
            "notes": "Load balancing",
        },
    )
    assert reassign.status_code == 201
    assert reassign.json()["reviewer_id"] == second_reviewer_user.id

    queue_resp = client.get(
        "/api/v1/assignments/my-claims",
        headers=make_auth_headers(second_reviewer_user),
    )
    assert queue_resp.status_code == 200
    assert queue_resp.json()["meta"]["total_items"] == 1

    history_resp = client.get(
        f"/api/v1/assignments/claims/{submitted_claim.id}/history",
        headers=admin_headers,
    )
    assert history_resp.status_code == 200
    history = history_resp.json()
    assert len(history) == 2
    assert sum(1 for item in history if item["is_active"]) == 1


def test_non_admin_cannot_assign_claim(
    client: TestClient, reviewer_user: User, submitted_claim: Claim
) -> None:
    resp = client.post(
        "/api/v1/assignments",
        headers=make_auth_headers(reviewer_user),
        json={"claim_id": submitted_claim.id, "reviewer_id": reviewer_user.id},
    )
    assert resp.status_code == 403
