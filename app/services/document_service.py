from __future__ import annotations

from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.logging import app_logger
from app.models.claim import Claim
from app.models.document import ClaimDocument
from app.models.enums import UserRole
from app.models.history import ClaimHistory
from app.models.user import User
from app.repositories.claim_repo import ClaimHistoryRepository, ClaimRepository
from app.repositories.document_repo import DocumentRepository
from app.services.audit_service import AuditService
from app.utils.file_validation import validate_and_inspect_upload


class DocumentService:
    """Handles secure validation, local storage, and authorized retrieval of claim documents."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.claim_repo = ClaimRepository(db)
        self.history_repo = ClaimHistoryRepository(db)
        self.audit = AuditService(db)

    def _assert_claim_access(self, claim: Claim, actor: User, *, write: bool = False) -> None:
        if actor.role == UserRole.ADMIN:
            return
        if actor.role == UserRole.CUSTOMER and claim.customer_id == actor.id:
            return
        if not write and actor.role == UserRole.REVIEWER and claim.assigned_reviewer_id == actor.id:
            return
        raise PermissionDeniedError("You are not authorized to access documents for this claim.")

    async def upload_document(
        self,
        *,
        claim_id: int,
        file: UploadFile,
        document_type: str,
        actor: User,
        ip_address: str | None = None,
    ) -> ClaimDocument:
        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundError(f"Claim with ID {claim_id} was not found.")
        self._assert_claim_access(claim, actor, write=True)

        content_bytes = await file.read()
        safe_orig, ext, stored_name, size_bytes, checksum = validate_and_inspect_upload(
            file.filename, content_bytes
        )

        upload_dir = settings.upload_path
        dest_path = (upload_dir / stored_name).resolve()
        # Extra defense against path traversal
        if upload_dir.resolve() not in dest_path.parents:
            raise PermissionDeniedError("Invalid document storage destination.")

        dest_path.write_bytes(content_bytes)

        doc = ClaimDocument(
            claim_id=claim.id,
            uploaded_by_id=actor.id,
            original_filename=safe_orig,
            stored_filename=stored_name,
            storage_path=str(dest_path),
            content_type=file.content_type or "application/octet-stream",
            file_extension=ext,
            file_size_bytes=size_bytes,
            sha256_checksum=checksum,
            document_type=document_type.strip().upper()[:80] or "SUPPORTING_DOCUMENT",
        )
        self.doc_repo.add(doc)
        self.history_repo.add(
            ClaimHistory(
                claim_id=claim.id,
                changed_by_id=actor.id,
                from_status=claim.status.value,
                to_status=claim.status.value,
                action="DOCUMENT_UPLOADED",
                comment=f"Uploaded document '{safe_orig}' ({doc.document_type}).",
            )
        )
        self.audit.record(
            user_id=actor.id,
            action="DOCUMENT_UPLOADED",
            entity_type="ClaimDocument",
            entity_id=doc.id,
            details={
                "claim_id": claim.id,
                "stored_filename": stored_name,
                "file_size_bytes": size_bytes,
                "sha256": checksum,
            },
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(doc)
        app_logger.info("Document uploaded claim_id=%s document_id=%s", claim.id, doc.id)
        return doc

    def list_claim_documents(self, claim_id: int, *, actor: User) -> list[ClaimDocument]:
        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundError(f"Claim with ID {claim_id} was not found.")
        self._assert_claim_access(claim, actor, write=False)
        return self.doc_repo.list_for_claim(claim_id)

    def get_document(self, document_id: int, *, actor: User) -> ClaimDocument:
        doc = self.doc_repo.get_by_id(document_id)
        if not doc:
            raise NotFoundError(f"Document with ID {document_id} was not found.")
        claim = self.claim_repo.get_by_id(doc.claim_id)
        if not claim:
            raise NotFoundError("Parent claim not found.")
        self._assert_claim_access(claim, actor, write=False)
        return doc

    def get_document_file_path(self, document_id: int, *, actor: User) -> tuple[ClaimDocument, Path]:
        doc = self.get_document(document_id, actor=actor)
        path = Path(doc.storage_path)
        if not path.is_file():
            raise NotFoundError("Stored document file is missing on server.")
        return doc, path

    def delete_document(
        self, document_id: int, *, actor: User, ip_address: str | None = None
    ) -> None:
        doc = self.get_document(document_id, actor=actor)
        claim = self.claim_repo.get_by_id(doc.claim_id)
        if not claim:
            raise NotFoundError("Parent claim not found.")
        self._assert_claim_access(claim, actor, write=True)

        path = Path(doc.storage_path)
        self.doc_repo.delete(doc)
        self.audit.record(
            user_id=actor.id,
            action="DOCUMENT_DELETED",
            entity_type="ClaimDocument",
            entity_id=document_id,
            details={"claim_id": claim.id, "stored_filename": doc.stored_filename},
            ip_address=ip_address,
        )
        self.db.commit()
        if path.is_file():
            path.unlink(missing_ok=True)
