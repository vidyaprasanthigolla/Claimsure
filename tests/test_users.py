from __future__ import annotations

from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import make_auth_headers


def test_admin_can_create_list_update_and_deactivate_user(
    client: TestClient, admin_user: User
) -> None:
    headers = make_auth_headers(admin_user)

    create_resp = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "reviewer.new@claimsure.example.com",
            "full_name": "Created Reviewer",
            "password": "ReviewerPass123",
            "role": "REVIEWER",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["role"] == "REVIEWER"

    list_resp = client.get("/api/v1/users?role=REVIEWER", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["meta"]["total_items"] >= 1

    patch_resp = client.patch(
        f"/api/v1/users/{created['id']}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["is_active"] is False


def test_admin_cannot_deactivate_self(client: TestClient, admin_user: User) -> None:
    resp = client.patch(
        f"/api/v1/users/{admin_user.id}/status",
        headers=make_auth_headers(admin_user),
        json={"is_active": False},
    )
    assert resp.status_code == 400


def test_reviewer_cannot_access_user_management(
    client: TestClient, reviewer_user: User
) -> None:
    resp = client.get("/api/v1/users", headers=make_auth_headers(reviewer_user))
    assert resp.status_code == 403
