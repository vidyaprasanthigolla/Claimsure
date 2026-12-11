from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict


class ClaimsByStatusItem(BaseModel):
    status: str
    count: int
    total_claimed_amount: Decimal
    total_approved_amount: Decimal


class ClaimsByDateRangeItem(BaseModel):
    claim_date: date
    count: int
    total_claimed_amount: Decimal


class ReviewerWorkloadItem(BaseModel):
    reviewer_id: int
    reviewer_name: str
    reviewer_email: str
    assigned_total: int
    under_review_count: int
    approved_count: int
    rejected_count: int


class ClaimsSummaryReport(BaseModel):
    total_claims: int
    pending_claims: int
    approved_claims: int
    rejected_claims: int
    total_claimed_amount: Decimal
    total_approved_amount: Decimal
    by_status: list[ClaimsByStatusItem]


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    action: str
    entity_type: str
    entity_id: str
    details: dict[str, Any] | None
    ip_address: str | None
    request_id: str | None
    created_at: datetime
