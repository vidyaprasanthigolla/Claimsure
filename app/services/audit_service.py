from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import app_logger, request_id_ctx, sanitize_log_data
from app.models.audit_log import AuditLog
from app.repositories.audit_repo import AuditRepository
from app.utils.pagination import build_pagination_meta


class AuditService:
    """Records and queries tamper-evident operational and security audit logs."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuditRepository(db)

    def record(
        self,
        *,
        user_id: int | None,
        action: str,
        entity_type: str,
        entity_id: str | int,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        safe_details = sanitize_log_data(details) if details else None
        entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=safe_details,
            ip_address=ip_address,
            request_id=request_id_ctx.get("-"),
        )
        self.repo.add(entry)
        app_logger.info(
            "Audit recorded action=%s entity_type=%s entity_id=%s user_id=%s",
            action,
            entity_type,
            entity_id,
            user_id,
        )
        return entry

    def list_logs(
        self,
        *,
        user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict[str, Any]:
        items, total = self.repo.list_logs(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }
