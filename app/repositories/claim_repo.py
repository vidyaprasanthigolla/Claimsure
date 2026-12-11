from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.claim import Claim
from app.models.enums import ClaimStatus, ClaimType
from app.models.history import ClaimHistory


class ClaimRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, claim_id: int) -> Claim | None:
        stmt = (
            select(Claim)
            .options(joinedload(Claim.customer_policy))
            .where(Claim.id == claim_id)
        )
        return self.db.scalar(stmt)

    def get_by_claim_number(self, claim_number: str) -> Claim | None:
        stmt = select(Claim).where(Claim.claim_number == claim_number)
        return self.db.scalar(stmt)

    def count_claims_for_customer_policy(
        self, customer_policy_id: int, exclude_claim_id: int | None = None
    ) -> int:
        stmt = select(func.count(Claim.id)).where(
            Claim.customer_policy_id == customer_policy_id,
            Claim.status != ClaimStatus.CANCELLED,
        )
        if exclude_claim_id is not None:
            stmt = stmt.where(Claim.id != exclude_claim_id)
        return self.db.scalar(stmt) or 0

    def find_potential_duplicate(
        self,
        *,
        customer_policy_id: int,
        claim_type: ClaimType,
        incident_date: date,
        claimed_amount: Decimal,
        exclude_claim_id: int | None = None,
    ) -> Claim | None:
        stmt = select(Claim).where(
            Claim.customer_policy_id == customer_policy_id,
            Claim.claim_type == claim_type,
            Claim.incident_date == incident_date,
            Claim.claimed_amount == claimed_amount,
            Claim.status != ClaimStatus.CANCELLED,
        )
        if exclude_claim_id is not None:
            stmt = stmt.where(Claim.id != exclude_claim_id)
        return self.db.scalar(stmt)

    def list_claims(
        self,
        *,
        customer_id: int | None = None,
        assigned_reviewer_id: int | None = None,
        status: ClaimStatus | None = None,
        claim_type: ClaimType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Claim], int]:
        stmt = select(Claim)
        count_stmt = select(func.count(Claim.id))

        filters = []
        if customer_id is not None:
            filters.append(Claim.customer_id == customer_id)
        if assigned_reviewer_id is not None:
            filters.append(Claim.assigned_reviewer_id == assigned_reviewer_id)
        if status is not None:
            filters.append(Claim.status == status)
        if claim_type is not None:
            filters.append(Claim.claim_type == claim_type)
        if date_from is not None:
            filters.append(Claim.incident_date >= date_from)
        if date_to is not None:
            filters.append(Claim.incident_date <= date_to)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Claim.claim_number.ilike(pattern), Claim.description.ilike(pattern)))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0

        sort_columns = {
            "created_at": Claim.created_at,
            "incident_date": Claim.incident_date,
            "claimed_amount": Claim.claimed_amount,
            "status": Claim.status,
        }
        sort_col = sort_columns.get(sort_by, Claim.created_at)
        order_fn = asc if sort_order.lower() == "asc" else desc

        stmt = (
            stmt.order_by(order_fn(sort_col))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).all()), total

    def add(self, claim: Claim) -> Claim:
        self.db.add(claim)
        self.db.flush()
        return claim


class ClaimHistoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, entry: ClaimHistory) -> ClaimHistory:
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_for_claim(self, claim_id: int) -> list[ClaimHistory]:
        stmt = (
            select(ClaimHistory)
            .where(ClaimHistory.claim_id == claim_id)
            .order_by(ClaimHistory.created_at.asc(), ClaimHistory.id.asc())
        )
        return list(self.db.scalars(stmt).all())
