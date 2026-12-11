from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import ClaimDocument


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, document_id: int) -> ClaimDocument | None:
        return self.db.get(ClaimDocument, document_id)

    def list_for_claim(self, claim_id: int) -> list[ClaimDocument]:
        stmt = (
            select(ClaimDocument)
            .where(ClaimDocument.claim_id == claim_id)
            .order_by(ClaimDocument.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def count_for_claim(self, claim_id: int) -> int:
        stmt = select(func.count(ClaimDocument.id)).where(ClaimDocument.claim_id == claim_id)
        return self.db.scalar(stmt) or 0

    def add(self, document: ClaimDocument) -> ClaimDocument:
        self.db.add(document)
        self.db.flush()
        return document

    def delete(self, document: ClaimDocument) -> None:
        self.db.delete(document)
        self.db.flush()
