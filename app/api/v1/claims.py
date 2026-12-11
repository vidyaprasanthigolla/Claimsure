from __future__ import annotations

from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.claim import Claim
from app.models.enums import ClaimStatus, ClaimType, UserRole
from app.models.history import ClaimHistory
from app.models.user import User
from app.schemas.claim import (
    ClaimCreate,
    ClaimDecision,
    ClaimHistoryResponse,
    ClaimReconsider,
    ClaimResponse,
    ClaimResubmit,
    ClaimUpdate,
    EligibilityCheckResult,
)
from app.schemas.common import PaginatedResponse
from app.services.claim_service import ClaimService

router = APIRouter(prefix="/claims", tags=["Claims"])


@router.post(
    "",
    response_model=ClaimResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or submit an insurance claim (Customer only)",
)
def create_claim(
    payload: ClaimCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    actor: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).create_claim(
        payload,
        actor=actor,
        background_tasks=background_tasks,
        ip_address=get_client_ip(request),
    )


@router.get(
    "",
    response_model=PaginatedResponse[ClaimResponse],
    summary="List claims scoped by role with filtering, sorting, search, and pagination",
)
def list_claims(
    status_filter: ClaimStatus | None = Query(default=None, alias="status"),
    claim_type: ClaimType | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
    sort_by: str = Query(
        default="created_at",
        pattern="^(created_at|incident_date|claimed_amount|status)$",
    ),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ClaimService(db).list_claims(
        actor=actor,
        status=status_filter,
        claim_type=claim_type,
        date_from=date_from,
        date_to=date_to,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{claim_id}",
    response_model=ClaimResponse,
    summary="Retrieve a single claim by ID",
)
def get_claim(
    claim_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).get_claim(claim_id, actor=actor)


@router.patch(
    "/{claim_id}",
    response_model=ClaimResponse,
    summary="Update a draft or info-requested claim (Customer owner only)",
)
def update_claim(
    claim_id: int,
    payload: ClaimUpdate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).update_claim(
        claim_id, payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.post(
    "/{claim_id}/submit",
    response_model=ClaimResponse,
    summary="Submit an existing draft claim for review",
)
def submit_draft_claim(
    claim_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    actor: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).submit_draft_claim(
        claim_id,
        actor=actor,
        background_tasks=background_tasks,
        ip_address=get_client_ip(request),
    )


@router.post(
    "/{claim_id}/check-eligibility",
    response_model=EligibilityCheckResult,
    summary="Evaluate configurable eligibility rules on a claim",
)
def check_claim_eligibility(
    claim_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EligibilityCheckResult:
    return ClaimService(db).check_claim_eligibility(claim_id, actor=actor)


@router.post(
    "/{claim_id}/decision",
    response_model=ClaimResponse,
    summary="Record a reviewer/admin decision (UNDER_REVIEW, ADDITIONAL_INFO_REQUIRED, APPROVED, REJECTED)",
)
def decide_claim(
    claim_id: int,
    payload: ClaimDecision,
    request: Request,
    background_tasks: BackgroundTasks,
    actor: User = Depends(require_roles(UserRole.REVIEWER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).decide_claim(
        claim_id,
        payload,
        actor=actor,
        background_tasks=background_tasks,
        ip_address=get_client_ip(request),
    )


@router.post(
    "/{claim_id}/resubmit",
    response_model=ClaimResponse,
    summary="Resubmit a claim after providing additional information (Customer owner only)",
)
def resubmit_claim(
    claim_id: int,
    payload: ClaimResubmit,
    request: Request,
    background_tasks: BackgroundTasks,
    actor: User = Depends(require_roles(UserRole.CUSTOMER)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).resubmit_claim(
        claim_id,
        payload,
        actor=actor,
        background_tasks=background_tasks,
        ip_address=get_client_ip(request),
    )


@router.post(
    "/{claim_id}/reconsider",
    response_model=ClaimResponse,
    summary="Reopen a rejected claim for formal reconsideration (Admin only)",
)
def reconsider_claim(
    claim_id: int,
    payload: ClaimReconsider,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).reconsider_rejected_claim(
        claim_id, payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.post(
    "/{claim_id}/cancel",
    response_model=ClaimResponse,
    summary="Cancel an eligible non-finalized claim",
)
def cancel_claim(
    claim_id: int,
    request: Request,
    actor: User = Depends(require_roles(UserRole.CUSTOMER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Claim:
    return ClaimService(db).cancel_claim(
        claim_id, actor=actor, ip_address=get_client_ip(request)
    )


@router.get(
    "/{claim_id}/history",
    response_model=list[ClaimHistoryResponse],
    summary="View the status transition history for a claim",
)
def get_claim_history(
    claim_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ClaimHistory]:
    return ClaimService(db).get_claim_history(claim_id, actor=actor)
