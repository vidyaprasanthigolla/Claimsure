from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import AdminUserCreate, UserUpdate
from app.services.audit_service import AuditService
from app.utils.pagination import build_pagination_meta


class UserService:
    """Administrative user management service."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.audit = AuditService(db)

    def list_users(
        self,
        *,
        role: UserRole | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        items, total = self.repo.list_users(
            role=role,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }

    def get_user(self, user_id: int) -> User:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundError(f"User with ID {user_id} was not found.")
        return user

    def create_user(
        self, payload: AdminUserCreate, *, actor: User, ip_address: str | None = None
    ) -> User:
        if self.repo.get_by_email(payload.email):
            raise ConflictError("A user with this email already exists.")

        user = User(
            email=payload.email.lower(),
            full_name=payload.full_name,
            phone=payload.phone,
            hashed_password=hash_password(payload.password),
            role=payload.role,
            is_active=payload.is_active,
        )
        self.repo.add(user)
        self.audit.record(
            user_id=actor.id,
            action="ADMIN_CREATED_USER",
            entity_type="User",
            entity_id=user.id,
            details={"created_role": user.role.value},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_user(
        self,
        user_id: int,
        payload: UserUpdate,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> User:
        user = self.get_user(user_id)
        changes: dict[str, Any] = {}
        update_data = payload.model_dump(exclude_unset=True)

        if user.id == actor.id and update_data.get("is_active") is False:
            raise BusinessRuleError("Administrators cannot deactivate their own account.")

        for field, value in update_data.items():
            old_val = getattr(user, field)
            if old_val != value:
                setattr(user, field, value)
                changes[field] = value.value if isinstance(value, UserRole) else value

        if changes:
            self.audit.record(
                user_id=actor.id,
                action="ADMIN_UPDATED_USER",
                entity_type="User",
                entity_id=user.id,
                details={"changes": changes},
                ip_address=ip_address,
            )
            self.db.commit()
            self.db.refresh(user)
        return user
