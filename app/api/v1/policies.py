from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.enums import PolicyCategory, UserRole
from app.models.policy import Policy
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.policy import (
    PolicyCreate,
    PolicyResponse,
    PolicyStatusUpdate,
    PolicyUpdate,
)
from app.services.policy_service import PolicyService

router = APIRouter(prefix="/policies", tags=["Policies"])


@router.get(
    "",
    response_model=PaginatedResponse[PolicyResponse],
    summary="List available insurance policy products",
)
def list_policies(
    category: PolicyCategory | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return PolicyService(db).list_policies(
        category=category,
        is_active=is_active,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=PolicyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new insurance policy product (Admin only)",
)
def create_policy(
    payload: PolicyCreate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Policy:
    return PolicyService(db).create_policy(
        payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.get(
    "/{policy_id}",
    response_model=PolicyResponse,
    summary="Retrieve a policy product by ID",
)
def get_policy(
    policy_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Policy:
    return PolicyService(db).get_policy(policy_id)


@router.put(
    "/{policy_id}",
    response_model=PolicyResponse,
    summary="Update a policy product (Admin only)",
)
def update_policy_put(
    policy_id: int,
    payload: PolicyUpdate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Policy:
    return PolicyService(db).update_policy(
        policy_id, payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.patch(
    "/{policy_id}",
    response_model=PolicyResponse,
    summary="Partially update a policy product (Admin only)",
)
def update_policy_patch(
    policy_id: int,
    payload: PolicyUpdate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Policy:
    return PolicyService(db).update_policy(
        policy_id, payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.patch(
    "/{policy_id}/status",
    response_model=PolicyResponse,
    summary="Activate or deactivate a policy product (Admin only)",
)
def set_policy_status(
    policy_id: int,
    payload: PolicyStatusUpdate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Policy:
    return PolicyService(db).set_policy_status(
        policy_id,
        is_active=payload.is_active,
        actor=actor,
        ip_address=get_client_ip(request),
    )
