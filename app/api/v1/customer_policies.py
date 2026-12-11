from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.enums import CustomerPolicyStatus, UserRole
from app.models.policy import CustomerPolicy
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.policy import (
    CustomerPolicyCreate,
    CustomerPolicyResponse,
    CustomerPolicyStatusUpdate,
)
from app.services.policy_service import PolicyService

router = APIRouter(prefix="/customer-policies", tags=["Customer Policies"])


@router.post(
    "",
    response_model=CustomerPolicyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Issue/associate an insurance policy to a customer (Admin only)",
)
def assign_policy_to_customer(
    payload: CustomerPolicyCreate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CustomerPolicy:
    return PolicyService(db).assign_policy_to_customer(
        payload, actor=actor, ip_address=get_client_ip(request)
    )


@router.get(
    "",
    response_model=PaginatedResponse[CustomerPolicyResponse],
    summary="List customer policies (customers see their own)",
)
def list_customer_policies(
    customer_id: int | None = None,
    status_filter: CustomerPolicyStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return PolicyService(db).list_customer_policies(
        actor=actor,
        customer_id=customer_id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{customer_policy_id}",
    response_model=CustomerPolicyResponse,
    summary="Retrieve a specific customer policy by ID",
)
def get_customer_policy(
    customer_policy_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerPolicy:
    return PolicyService(db).get_customer_policy(customer_policy_id, actor=actor)


@router.patch(
    "/{customer_policy_id}/status",
    response_model=CustomerPolicyResponse,
    summary="Update a customer policy status (Admin only)",
)
def update_customer_policy_status(
    customer_policy_id: int,
    payload: CustomerPolicyStatusUpdate,
    request: Request,
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CustomerPolicy:
    return PolicyService(db).update_customer_policy_status(
        customer_policy_id,
        status=payload.status,
        actor=actor,
        ip_address=get_client_ip(request),
    )
