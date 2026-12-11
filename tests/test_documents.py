from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import settings
from app.models import Claim, User
from tests.conftest import make_auth_headers


def test_upload_list_download_and_delete_valid_pdf_document(
    client: TestClient, customer_user: User, submitted_claim: Claim
) -> None:
    headers = make_auth_headers(customer_user)
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"

    upload_resp = client.post(
        f"/api/v1/documents/claims/{submitted_claim.id}",
        headers=headers,
        files={"file": ("medical_bill.pdf", pdf_bytes, "application/pdf")},
        data={"document_type": "MEDICAL_BILL"},
    )
    assert upload_resp.status_code == 201
    doc = upload_resp.json()
    assert doc["original_filename"] == "medical_bill.pdf"
    assert doc["stored_filename"].endswith(".pdf")
    assert doc["stored_filename"] != "medical_bill.pdf"

    list_resp = client.get(
        f"/api/v1/documents/claims/{submitted_claim.id}", headers=headers
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    dl_resp = client.get(f"/api/v1/documents/{doc['id']}/download", headers=headers)
    assert dl_resp.status_code == 200
    assert dl_resp.content == pdf_bytes

    del_resp = client.delete(f"/api/v1/documents/{doc['id']}", headers=headers)
    assert del_resp.status_code == 204


def test_reject_unsupported_extension_spoofed_magic_bytes_and_oversized_file(
    client: TestClient, customer_user: User, submitted_claim: Claim
) -> None:
    headers = make_auth_headers(customer_user)

    bad_ext = client.post(
        f"/api/v1/documents/claims/{submitted_claim.id}",
        headers=headers,
        files={"file": ("payload.exe", b"MZ1234", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    spoofed_pdf = client.post(
        f"/api/v1/documents/claims/{submitted_claim.id}",
        headers=headers,
        files={"file": ("fake.pdf", b"NOT_A_REAL_PDF", "application/pdf")},
    )
    assert spoofed_pdf.status_code == 400

    oversized = b"%PDF-1.4\n" + (b"A" * (settings.MAX_UPLOAD_SIZE_BYTES + 100))
    too_big = client.post(
        f"/api/v1/documents/claims/{submitted_claim.id}",
        headers=headers,
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert too_big.status_code == 400


def test_unauthorized_document_access_blocked(
    client: TestClient,
    customer_user: User,
    other_customer_user: User,
    submitted_claim: Claim,
) -> None:
    pdf_bytes = b"%PDF-1.4\nSample"
    upload_resp = client.post(
        f"/api/v1/documents/claims/{submitted_claim.id}",
        headers=make_auth_headers(customer_user),
        files={"file": ("receipt.pdf", pdf_bytes, "application/pdf")},
    )
    doc_id = upload_resp.json()["id"]

    other_headers = make_auth_headers(other_customer_user)
    assert (
        client.get(f"/api/v1/documents/{doc_id}", headers=other_headers).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/documents/{doc_id}/download", headers=other_headers
        ).status_code
        == 403
    )
