from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ClaimStatus, ClaimType

if TYPE_CHECKING:
    from app.models.assignment import ClaimAssignment
    from app.models.document import ClaimDocument
    from app.models.history import ClaimHistory
    from app.models.policy import CustomerPolicy
    from app.models.user import User


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Claim(Base):
    """Customer insurance claim tracked across its entire processing lifecycle."""

    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("claimed_amount > 0", name="positive_claimed_amount"),
        CheckConstraint(
            "approved_amount IS NULL OR approved_amount >= 0",
            name="non_negative_approved_amount",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    claim_number: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    customer_policy_id: Mapped[int] = mapped_column(
        ForeignKey("customer_policies.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    assigned_reviewer_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    claim_type: Mapped[ClaimType] = mapped_column(
        SAEnum(ClaimType, name="claim_type"),
        index=True,
        nullable=False,
    )
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    incident_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    claimed_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    approved_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    incident_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ClaimStatus] = mapped_column(
        SAEnum(ClaimStatus, name="claim_status"),
        default=ClaimStatus.DRAFT,
        index=True,
        nullable=False,
    )
    eligibility_passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    eligibility_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    customer: Mapped[User] = relationship(
        back_populates="claims",
        foreign_keys=[customer_id],
    )
    assigned_reviewer: Mapped[User | None] = relationship(
        back_populates="assigned_claims",
        foreign_keys=[assigned_reviewer_id],
    )
    customer_policy: Mapped[CustomerPolicy] = relationship(back_populates="claims")
    documents: Mapped[list[ClaimDocument]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        order_by="ClaimDocument.created_at.desc()",
    )
    assignments: Mapped[list[ClaimAssignment]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        order_by="ClaimAssignment.assigned_at.desc()",
    )
    history_entries: Mapped[list[ClaimHistory]] = relationship(
        back_populates="claim",
        cascade="all, delete-orphan",
        order_by="ClaimHistory.created_at.asc()",
    )
