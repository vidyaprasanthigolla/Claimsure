from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.logging import security_logger
from app.core.security import create_access_token, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import (
    PasswordChange,
    ProfileUpdate,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from app.services.audit_service import AuditService


class AuthService:
    """Handles customer registration, credential verification, and JWT issuance."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.audit = AuditService(db)

    def register(self, payload: UserCreate, *, ip_address: str | None = None) -> User:
        existing = self.user_repo.get_by_email(payload.email)
        if existing:
            security_logger.warning("Registration rejected for duplicate email.")
            raise ConflictError("An account with this email already exists.")

        user = User(
            email=payload.email.lower(),
            full_name=payload.full_name,
            phone=payload.phone,
            hashed_password=hash_password(payload.password),
            role=UserRole.CUSTOMER,
            is_active=True,
        )
        self.user_repo.add(user)
        self.audit.record(
            user_id=user.id,
            action="USER_REGISTERED",
            entity_type="User",
            entity_id=user.id,
            details={"role": user.role.value},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(user)
        security_logger.info("New customer registered user_id=%s", user.id)
        return user

    def login(
        self, email: str, password: str, *, ip_address: str | None = None
    ) -> TokenResponse:
        user = self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            security_logger.warning("Authentication failed for login attempt.")
            raise AuthenticationError("Invalid email or password.")

        if not user.is_active:
            security_logger.warning("Inactive user login attempt user_id=%s", user.id)
            raise AuthenticationError("Your account is deactivated. Contact support.")

        token = create_access_token(subject=user.id, role=user.role.value)
        self.audit.record(
            user_id=user.id,
            action="USER_LOGGED_IN",
            entity_type="User",
            entity_id=user.id,
            details={"role": user.role.value},
            ip_address=ip_address,
        )
        self.db.commit()
        security_logger.info("User authenticated successfully user_id=%s", user.id)
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            user=UserResponse.model_validate(user),
        )

    def update_profile(
        self, user: User, payload: ProfileUpdate, *, ip_address: str | None = None
    ) -> User:
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        if update_data:
            self.audit.record(
                user_id=user.id,
                action="USER_PROFILE_UPDATED",
                entity_type="User",
                entity_id=user.id,
                details={"updated_fields": list(update_data.keys())},
                ip_address=ip_address,
            )
            self.db.commit()
            self.db.refresh(user)
        return user

    def change_password(
        self, user: User, payload: PasswordChange, *, ip_address: str | None = None
    ) -> None:
        if not verify_password(payload.current_password, user.hashed_password):
            security_logger.warning("Password change rejected user_id=%s", user.id)
            raise AuthenticationError("Current password is incorrect.")
        user.hashed_password = hash_password(payload.new_password)
        self.audit.record(
            user_id=user.id,
            action="USER_PASSWORD_CHANGED",
            entity_type="User",
            entity_id=user.id,
            ip_address=ip_address,
        )
        self.db.commit()

    def logout(self, user: User, *, ip_address: str | None = None) -> None:
        self.audit.record(
            user_id=user.id,
            action="USER_LOGGED_OUT",
            entity_type="User",
            entity_id=user.id,
            ip_address=ip_address,
        )
        self.db.commit()
