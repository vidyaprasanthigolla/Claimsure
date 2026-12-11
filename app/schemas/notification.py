from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import NotificationType


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    claim_id: int | None
    notification_type: NotificationType
    title: str
    message: str
    is_read: bool
    created_at: datetime
