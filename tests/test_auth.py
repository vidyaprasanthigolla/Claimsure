from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models import User
from tests.conftest import make_auth_headers


def test_register_customer_success(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.customer@example.com",
            "full_name": "New Customer",
            "phone": "+1-555-0199",
            "password": "StrongPass123",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new.customer@example.com"
    assert data["role"] == "CUSTOMER"
    assert "hashed_password" not in data


def test_register_duplicate_email_returns_conflict(
    client: TestClient, customer_user: User
) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": customer_user.email,
            "full_name": "Duplicate User",
            "password": "StrongPass123",
        },
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "CONFLICT"


def test_login_json_and_oauth2_token_success(
    client: TestClient, customer_user: User
) -> None:
    json_resp = client.post(
        "/api/v1/auth/login",
        json={"email": customer_user.email, "password": "CustomerPass123"},
    )
    assert json_resp.status_code == 200
    body = json_resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == customer_user.email

    form_resp = client.post(
        "/api/v1/auth/token",
        data={"username": customer_user.email, "password": "CustomerPass123"},
    )
    assert form_resp.status_code == 200
    assert "access_token" in form_resp.json()


def test_login_incorrect_password_returns_401(
    client: TestClient, customer_user: User
) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": customer_user.email, "password": "WrongPassword999"},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "AUTHENTICATION_ERROR"


def test_inactive_user_cannot_login(
    client: TestClient, db_session: Session, customer_user: User
) -> None:
    customer_user.is_active = False
    db_session.commit()

    resp = client.post(
        "/api/v1/auth/login",
        json={"email": customer_user.email, "password": "CustomerPass123"},
    )
    assert resp.status_code == 401


def test_protected_endpoint_rejects_missing_invalid_and_expired_tokens(
    client: TestClient, customer_user: User
) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401

    invalid_resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert invalid_resp.status_code == 401

    expired_token = create_access_token(
        subject=customer_user.id,
        role=customer_user.role.value,
        expires_delta=timedelta(minutes=-5),
    )
    expired_resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert expired_resp.status_code == 401
    assert "expired" in expired_resp.json()["error"]["message"].lower()


def test_role_based_access_blocks_customer_from_admin_route(
    client: TestClient, customer_user: User
) -> None:
    resp = client.get("/api/v1/users", headers=make_auth_headers(customer_user))
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "PERMISSION_DENIED"


def test_update_profile_and_change_password(
    client: TestClient, customer_user: User
) -> None:
    headers = make_auth_headers(customer_user)
    upd = client.put(
        "/api/v1/auth/me",
        headers=headers,
        json={"full_name": "Updated Customer Name", "phone": "+1-555-9999"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Updated Customer Name"

    pwd = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": "CustomerPass123",
            "new_password": "NewCustomerPass456",
        },
    )
    assert pwd.status_code == 200

    login_new = client.post(
        "/api/v1/auth/login",
        json={"email": customer_user.email, "password": "NewCustomerPass456"},
    )
    assert login_new.status_code == 200
