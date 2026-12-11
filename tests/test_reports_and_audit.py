from __future__ import annotations

import logging
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.logging import sanitize_log_data
from app.models import Claim, User
from tests.conftest import make_auth_headers


def test_reports_summary_workload_and_csv_export(
    client: TestClient,
    admin_user: User,
    reviewer_user: User,
    submitted_claim: Claim,
) -> None:
    admin_headers = make_auth_headers(admin_user)

    client.post(
        "/api/v1/assignments",
        headers=admin_headers,
        json={"claim_id": submitted_claim.id, "reviewer_id": reviewer_user.id},
    )
    client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(reviewer_user),
        json={"decision": "APPROVED", "approved_amount": "1500.00"},
    )

    summary_resp = client.get("/api/v1/reports/summary", headers=admin_headers)
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["total_claims"] == 1
    assert summary["approved_claims"] == 1
    assert summary["total_approved_amount"] == "1500.00"

    workload_resp = client.get(
        "/api/v1/reports/reviewer-workload", headers=admin_headers
    )
    assert workload_resp.status_code == 200
    assert workload_resp.json()[0]["approved_count"] == 1

    csv_resp = client.get("/api/v1/reports/export/csv", headers=admin_headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert submitted_claim.claim_number in csv_resp.text


def test_audit_logs_and_notifications_recorded_without_leaking_secrets(
    client: TestClient,
    admin_user: User,
    customer_user: User,
    submitted_claim: Claim,
) -> None:
    # Trigger login & notification creation
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": customer_user.email, "password": "CustomerPass123"},
    )
    assert login_resp.status_code == 200

    # Approve via admin so customer gets notification + audit trail
    client.post(
        f"/api/v1/claims/{submitted_claim.id}/decision",
        headers=make_auth_headers(admin_user),
        json={"decision": "APPROVED"},
    )

    notifs = client.get(
        "/api/v1/notifications", headers=make_auth_headers(customer_user)
    )
    assert notifs.status_code == 200
    assert notifs.json()["meta"]["total_items"] >= 1
    notif_id = notifs.json()["items"][0]["id"]

    mark_read = client.patch(
        f"/api/v1/notifications/{notif_id}/read",
        headers=make_auth_headers(customer_user),
    )
    assert mark_read.status_code == 200
    assert mark_read.json()["is_read"] is True

    audits = client.get(
        "/api/v1/reports/audit-logs", headers=make_auth_headers(admin_user)
    )
    assert audits.status_code == 200
    actions = {row["action"] for row in audits.json()["items"]}
    assert "USER_LOGGED_IN" in actions
    assert "CLAIM_APPROVED" in actions

    # Ensure log files do not contain plaintext passwords or JWT secrets
    for handler in logging.getLogger("claimsure").handlers:
        handler.flush()
    app_log = Path(settings.LOG_DIR) / "claimsure_app.log"
    if app_log.exists():
        content = app_log.read_text(encoding="utf-8")
        assert "CustomerPass123" not in content
        assert settings.SECRET_KEY not in content


def test_sanitize_log_data_redacts_sensitive_fields() -> None:
    raw = {
        "email": "user@example.com",
        "password": "MySecretPassword1",
        "token": "abc.def.ghi",
        "nested": {"access_token": "xyz"},
    }
    clean = sanitize_log_data(raw)
    assert clean["email"] == "user@example.com"
    assert clean["password"] == "***REDACTED***"
    assert clean["token"] == "***REDACTED***"
    assert clean["nested"]["access_token"] == "***REDACTED***"
