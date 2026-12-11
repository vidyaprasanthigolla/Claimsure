from __future__ import annotations

from datetime import date
from io import StringIO

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.db.session import get_db
from app.models.enums import ClaimStatus, UserRole
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.report import (
    AuditLogResponse,
    ClaimsByDateRangeItem,
    ClaimsSummaryReport,
    ReviewerWorkloadItem,
)
from app.services.audit_service import AuditService
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports & Audit Logs (Admin)"])


@router.get(
    "/summary",
    response_model=ClaimsSummaryReport,
    summary="Get overall claims metrics and status breakdown (Admin only)",
)
def get_claims_summary(
    date_from: date | None = None,
    date_to: date | None = None,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ClaimsSummaryReport:
    return ReportService(db).get_summary(date_from=date_from, date_to=date_to)


@router.get(
    "/by-date-range",
    response_model=list[ClaimsByDateRangeItem],
    summary="Get daily claim counts and amounts within a date range (Admin only)",
)
def get_claims_by_date_range(
    date_from: date | None = None,
    date_to: date | None = None,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[ClaimsByDateRangeItem]:
    return ReportService(db).get_claims_by_date_range(
        date_from=date_from, date_to=date_to
    )


@router.get(
    "/reviewer-workload",
    response_model=list[ReviewerWorkloadItem],
    summary="Get reviewer workload distribution (Admin only)",
)
def get_reviewer_workload(
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[ReviewerWorkloadItem]:
    return ReportService(db).get_reviewer_workload()


@router.get(
    "/export/csv",
    summary="Export claims analytics report as CSV using Pandas (Admin only)",
)
def export_claims_csv(
    status_filter: ClaimStatus | None = Query(default=None, alias="status"),
    date_from: date | None = None,
    date_to: date | None = None,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    csv_data = ReportService(db).export_claims_csv(
        status=status_filter, date_from=date_from, date_to=date_to
    )
    buffer = StringIO(csv_data)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=claims_report.csv"},
    )


@router.get(
    "/audit-logs",
    response_model=PaginatedResponse[AuditLogResponse],
    summary="Query operational and security audit logs (Admin only)",
)
def list_audit_logs(
    user_id: int | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    _: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return AuditService(db).list_logs(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        page=page,
        page_size=page_size,
    )
