from __future__ import annotations

from datetime import date
from decimal import Decimal

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.enums import ClaimStatus, UserRole
from app.models.user import User
from app.schemas.report import (
    ClaimsByDateRangeItem,
    ClaimsByStatusItem,
    ClaimsSummaryReport,
    ReviewerWorkloadItem,
)

PENDING_STATUSES = {
    ClaimStatus.SUBMITTED,
    ClaimStatus.UNDER_REVIEW,
    ClaimStatus.ADDITIONAL_INFO_REQUIRED,
    ClaimStatus.RESUBMITTED,
}


class ReportService:
    """Provides SQL-aggregated analytics and Pandas-backed CSV exports."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_summary(
        self, *, date_from: date | None = None, date_to: date | None = None
    ) -> ClaimsSummaryReport:
        stmt = select(
            Claim.status,
            func.count(Claim.id),
            func.coalesce(func.sum(Claim.claimed_amount), 0),
            func.coalesce(func.sum(Claim.approved_amount), 0),
        ).group_by(Claim.status)

        if date_from is not None:
            stmt = stmt.where(Claim.incident_date >= date_from)
        if date_to is not None:
            stmt = stmt.where(Claim.incident_date <= date_to)

        rows = self.db.execute(stmt).all()

        by_status: list[ClaimsByStatusItem] = []
        total_claims = 0
        pending_claims = 0
        approved_claims = 0
        rejected_claims = 0
        total_claimed = Decimal("0.00")
        total_approved = Decimal("0.00")

        for status_val, count, claimed_sum, approved_sum in rows:
            claimed_dec = Decimal(str(claimed_sum))
            approved_dec = Decimal(str(approved_sum))
            by_status.append(
                ClaimsByStatusItem(
                    status=status_val.value if hasattr(status_val, "value") else str(status_val),
                    count=int(count),
                    total_claimed_amount=claimed_dec,
                    total_approved_amount=approved_dec,
                )
            )
            total_claims += int(count)
            total_claimed += claimed_dec
            total_approved += approved_dec

            if status_val in PENDING_STATUSES:
                pending_claims += int(count)
            elif status_val == ClaimStatus.APPROVED:
                approved_claims += int(count)
            elif status_val == ClaimStatus.REJECTED:
                rejected_claims += int(count)

        return ClaimsSummaryReport(
            total_claims=total_claims,
            pending_claims=pending_claims,
            approved_claims=approved_claims,
            rejected_claims=rejected_claims,
            total_claimed_amount=total_claimed,
            total_approved_amount=total_approved,
            by_status=by_status,
        )

    def get_claims_by_date_range(
        self, *, date_from: date | None = None, date_to: date | None = None
    ) -> list[ClaimsByDateRangeItem]:
        stmt = select(
            Claim.incident_date,
            func.count(Claim.id),
            func.coalesce(func.sum(Claim.claimed_amount), 0),
        ).group_by(Claim.incident_date).order_by(Claim.incident_date.asc())

        if date_from is not None:
            stmt = stmt.where(Claim.incident_date >= date_from)
        if date_to is not None:
            stmt = stmt.where(Claim.incident_date <= date_to)

        rows = self.db.execute(stmt).all()
        return [
            ClaimsByDateRangeItem(
                claim_date=row[0],
                count=int(row[1]),
                total_claimed_amount=Decimal(str(row[2])),
            )
            for row in rows
        ]

    def get_reviewer_workload(self) -> list[ReviewerWorkloadItem]:
        reviewers = list(
            self.db.scalars(select(User).where(User.role == UserRole.REVIEWER)).all()
        )
        results: list[ReviewerWorkloadItem] = []
        for rev in reviewers:
            claims = list(
                self.db.scalars(select(Claim).where(Claim.assigned_reviewer_id == rev.id)).all()
            )
            results.append(
                ReviewerWorkloadItem(
                    reviewer_id=rev.id,
                    reviewer_name=rev.full_name,
                    reviewer_email=rev.email,
                    assigned_total=len(claims),
                    under_review_count=sum(
                        1 for c in claims if c.status == ClaimStatus.UNDER_REVIEW
                    ),
                    approved_count=sum(1 for c in claims if c.status == ClaimStatus.APPROVED),
                    rejected_count=sum(1 for c in claims if c.status == ClaimStatus.REJECTED),
                )
            )
        return results

    def export_claims_csv(
        self,
        *,
        status: ClaimStatus | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> str:
        stmt = select(Claim).order_by(Claim.created_at.desc())
        if status is not None:
            stmt = stmt.where(Claim.status == status)
        if date_from is not None:
            stmt = stmt.where(Claim.incident_date >= date_from)
        if date_to is not None:
            stmt = stmt.where(Claim.incident_date <= date_to)

        claims = list(self.db.scalars(stmt).all())
        records = [
            {
                "claim_id": c.id,
                "claim_number": c.claim_number,
                "customer_id": c.customer_id,
                "customer_policy_id": c.customer_policy_id,
                "assigned_reviewer_id": c.assigned_reviewer_id,
                "claim_type": c.claim_type.value,
                "claimed_amount": str(c.claimed_amount),
                "approved_amount": str(c.approved_amount) if c.approved_amount is not None else "",
                "incident_date": c.incident_date.isoformat(),
                "status": c.status.value,
                "eligibility_passed": c.eligibility_passed,
                "created_at": c.created_at.isoformat(),
            }
            for c in claims
        ]
        columns = [
            "claim_id",
            "claim_number",
            "customer_id",
            "customer_policy_id",
            "assigned_reviewer_id",
            "claim_type",
            "claimed_amount",
            "approved_amount",
            "incident_date",
            "status",
            "eligibility_passed",
            "created_at",
        ]
        df = pd.DataFrame(records, columns=columns)
        return df.to_csv(index=False)
