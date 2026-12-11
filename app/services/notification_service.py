from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.logging import app_logger, error_logger
from app.models.enums import NotificationType
from app.models.notification import Notification
from app.repositories.notification_repo import NotificationRepository
from app.utils.pagination import build_pagination_meta


class NotificationService:
    """Manages internal workflow notifications for users."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = NotificationRepository(db)

    def create_notification(
        self,
        *,
        user_id: int,
        claim_id: int | None,
        notification_type: NotificationType,
        title: str,
        message: str,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            claim_id=claim_id,
            notification_type=notification_type,
            title=title,
            message=message,
        )
        self.repo.add(notification)
        app_logger.info(
            "Notification queued user_id=%s claim_id=%s type=%s",
            user_id,
            claim_id,
            notification_type.value,
        )
        return notification

    def list_for_user(
        self,
        *,
        user_id: int,
        unread_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        items, total = self.repo.list_for_user(
            user_id=user_id,
            unread_only=unread_only,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }

    def mark_read(self, *, notification_id: int, user_id: int) -> Notification:
        notification = self.repo.get_by_id(notification_id)
        if not notification:
            raise NotFoundError("Notification not found.")
        if notification.user_id != user_id:
            raise PermissionDeniedError("You cannot modify another user's notification.")
        notification.is_read = True
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def mark_all_read(self, *, user_id: int) -> int:
        count = self.repo.mark_all_read(user_id)
        self.db.commit()
        return count


def dispatch_notification_task(
    session_factory: sessionmaker[Session],
    *,
    user_id: int,
    claim_id: int | None,
    notification_type: NotificationType,
    title: str,
    message: str,
) -> None:
    """FastAPI background task helper that persists a notification safely."""
    db = session_factory()
    try:
        service = NotificationService(db)
        service.create_notification(
            user_id=user_id,
            claim_id=claim_id,
            notification_type=notification_type,
            title=title,
            message=message,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        error_logger.exception(
            "Background notification task failed user_id=%s claim_id=%s error=%s",
            user_id,
            claim_id,
            type(exc).__name__,
        )
    finally:
        db.close()
