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
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import CustomerPolicyStatus, PolicyCategory

if TYPE_CHECKING:
    from app.models.claim import Claim
    from app.models.user import User


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Policy(Base):
    """Master insurance policy product definition with coverage limits and rules."""

    __tablename__ = "policies"
    __table_args__ = (
        CheckConstraint("coverage_limit > 0", name="positive_coverage_limit"),
        CheckConstraint("deductible_amount >= 0", name="non_negative_deductible"),
        CheckConstraint("premium_amount > 0", name="positive_premium_amount"),
        CheckConstraint("duration_days > 0", name="positive_duration_days"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    policy_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[PolicyCategory] = mapped_column(
        SAEnum(PolicyCategory, name="policy_category"),
        index=True,
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    coverage_limit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    deductible_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    premium_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, default=365, nullable=False)
    allowed_claim_types: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    eligibility_rules: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    customer_policies: Mapped[list[CustomerPolicy]] = relationship(back_populates="policy")


class CustomerPolicy(Base):
    """Association between a customer and an insurance policy with validity dates."""

    __tablename__ = "customer_policies"
    __table_args__ = (
        CheckConstraint("expiry_date >= start_date", name="valid_policy_period"),
        CheckConstraint(
            "custom_coverage_limit IS NULL OR custom_coverage_limit > 0",
            name="positive_custom_coverage_limit",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    policy_number: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    policy_id: Mapped[int] = mapped_column(
        ForeignKey("policies.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    custom_coverage_limit: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    status: Mapped[CustomerPolicyStatus] = mapped_column(
        SAEnum(CustomerPolicyStatus, name="customer_policy_status"),
        default=CustomerPolicyStatus.ACTIVE,
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    customer: Mapped[User] = relationship(
        back_populates="customer_policies",
        foreign_keys=[customer_id],
    )
    policy: Mapped[Policy] = relationship(back_populates="customer_policies")
    claims: Mapped[list[Claim]] = relationship(back_populates="customer_policy")

    @property
    def effective_coverage_limit(self) -> Decimal:
        if self.custom_coverage_limit is not None:
            return self.custom_coverage_limit
        return self.policy.coverage_limit
