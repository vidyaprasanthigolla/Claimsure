from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.claim import Claim
    from app.models.notification import Notification
    from app.models.policy import CustomerPolicy


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Application user account supporting CUSTOMER, REVIEWER, and ADMIN roles."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole, name="user_role"),
        default=UserRole.CUSTOMER,
        index=True,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    customer_policies: Mapped[list[CustomerPolicy]] = relationship(
        back_populates="customer",
        foreign_keys="CustomerPolicy.customer_id",
    )
    claims: Mapped[list[Claim]] = relationship(
        back_populates="customer",
        foreign_keys="Claim.customer_id",
    )
    assigned_claims: Mapped[list[Claim]] = relationship(
        back_populates="assigned_reviewer",
        foreign_keys="Claim.assigned_reviewer_id",
    )
    notifications: Mapped[list[Notification]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="user")
