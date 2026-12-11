from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.notification import Notification
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.notification import NotificationResponse
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get(
    "",
    response_model=PaginatedResponse[NotificationResponse],
    summary="List notifications for the authenticated user",
)
def list_my_notifications(
    unread_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return NotificationService(db).list_for_user(
        user_id=actor.id,
        unread_only=unread_only,
        page=page,
        page_size=page_size,
    )


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
    summary="Mark a specific notification as read",
)
def mark_notification_read(
    notification_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Notification:
    return NotificationService(db).mark_read(
        notification_id=notification_id, user_id=actor.id
    )


@router.post(
    "/read-all",
    response_model=MessageResponse,
    summary="Mark all notifications for the current user as read",
)
def mark_all_notifications_read(
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    count = NotificationService(db).mark_all_read(user_id=actor.id)
    return MessageResponse(message=f"Marked {count} notification(s) as read.")
