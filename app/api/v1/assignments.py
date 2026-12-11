from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.assignment import ClaimAssignment
from app.models.enums import ClaimStatus, UserRole
from app.models.user import User
from app.schemas.assignment import ClaimAssignRequest, ClaimAssignmentResponse
from app.schemas.claim import ClaimResponse
from app.schemas.common import PaginatedResponse
from app.services.assignment_service import AssignmentService

router = APIRouter(prefix="/assignments", tags=["Claim Assignments"])


@router.post(
    "",
    response_model=ClaimAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign or reassign a claim to a reviewer (Admin only)",
)
def assign_claim(
    payload: ClaimAssignRequest,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ClaimAssignment:
    return AssignmentService(db).assign_claim(
        payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.get(
    "/my-claims",
    response_model=PaginatedResponse[ClaimResponse],
    summary="List claims assigned to the currently logged-in reviewer",
)
def list_my_assigned_claims(
    status_filter: ClaimStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(require_roles(UserRole.REVIEWER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return AssignmentService(db).list_my_assigned_claims(
        reviewer=actor,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/claims/{claim_id}/history",
    response_model=list[ClaimAssignmentResponse],
    summary="View reviewer assignment history for a claim",
)
def get_assignment_history(
    claim_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ClaimAssignment]:
    return AssignmentService(db).list_assignment_history(claim_id, actor=actor)
