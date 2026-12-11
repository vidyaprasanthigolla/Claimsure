from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assignment import ClaimAssignment


class AssignmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_active_for_claim(self, claim_id: int) -> ClaimAssignment | None:
        stmt = select(ClaimAssignment).where(
            ClaimAssignment.claim_id == claim_id,
            ClaimAssignment.is_active.is_(True),
        )
        return self.db.scalar(stmt)

    def list_for_claim(self, claim_id: int) -> list[ClaimAssignment]:
        stmt = (
            select(ClaimAssignment)
            .where(ClaimAssignment.claim_id == claim_id)
            .order_by(ClaimAssignment.assigned_at.desc(), ClaimAssignment.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def add(self, assignment: ClaimAssignment) -> ClaimAssignment:
        self.db.add(assignment)
        self.db.flush()
        return assignment
