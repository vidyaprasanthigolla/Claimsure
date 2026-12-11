from __future__ import annotations

from datetime import date, timedelta
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError, PermissionDeniedError
from app.models.enums import CustomerPolicyStatus, PolicyCategory, UserRole
from app.models.policy import CustomerPolicy, Policy
from app.models.user import User
from app.repositories.policy_repo import CustomerPolicyRepository, PolicyRepository
from app.repositories.user_repo import UserRepository
from app.schemas.policy import CustomerPolicyCreate, PolicyCreate, PolicyUpdate
from app.services.audit_service import AuditService
from app.utils.pagination import build_pagination_meta


class PolicyService:
    """Manages insurance policy products and customer policy enrollments."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.policy_repo = PolicyRepository(db)
        self.cp_repo = CustomerPolicyRepository(db)
        self.user_repo = UserRepository(db)
        self.audit = AuditService(db)

    def create_policy(
        self, payload: PolicyCreate, *, actor: User, ip_address: str | None = None
    ) -> Policy:
        if self.policy_repo.get_by_code(payload.policy_code):
            raise ConflictError(f"Policy code '{payload.policy_code}' already exists.")

        policy = Policy(
            policy_code=payload.policy_code,
            name=payload.name,
            category=payload.category,
            description=payload.description,
            coverage_limit=payload.coverage_limit,
            deductible_amount=payload.deductible_amount,
            premium_amount=payload.premium_amount,
            duration_days=payload.duration_days,
            allowed_claim_types=[ct.value for ct in payload.allowed_claim_types],
            eligibility_rules=payload.eligibility_rules.model_dump(),
            is_active=payload.is_active,
        )
        self.policy_repo.add(policy)
        self.audit.record(
            user_id=actor.id,
            action="POLICY_CREATED",
            entity_type="Policy",
            entity_id=policy.id,
            details={"policy_code": policy.policy_code},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(policy)
        return policy

    def list_policies(
        self,
        *,
        category: PolicyCategory | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        items, total = self.policy_repo.list_policies(
            category=category,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }

    def get_policy(self, policy_id: int) -> Policy:
        policy = self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError(f"Policy with ID {policy_id} was not found.")
        return policy

    def update_policy(
        self,
        policy_id: int,
        payload: PolicyUpdate,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> Policy:
        policy = self.get_policy(policy_id)
        update_data = payload.model_dump(exclude_unset=True)

        new_coverage = update_data.get("coverage_limit", policy.coverage_limit)
        new_deductible = update_data.get("deductible_amount", policy.deductible_amount)
        if new_deductible >= new_coverage:
            raise BusinessRuleError("deductible_amount must be strictly less than coverage_limit.")

        if "allowed_claim_types" in update_data and update_data["allowed_claim_types"] is not None:
            update_data["allowed_claim_types"] = [
                ct.value if hasattr(ct, "value") else str(ct)
                for ct in update_data["allowed_claim_types"]
            ]

        if "eligibility_rules" in update_data and update_data["eligibility_rules"] is not None:
            if hasattr(update_data["eligibility_rules"], "model_dump"):
                update_data["eligibility_rules"] = update_data["eligibility_rules"].model_dump()

        for field, value in update_data.items():
            setattr(policy, field, value)

        self.audit.record(
            user_id=actor.id,
            action="POLICY_UPDATED",
            entity_type="Policy",
            entity_id=policy.id,
            details={"updated_fields": list(update_data.keys())},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(policy)
        return policy

    def set_policy_status(
        self, policy_id: int, *, is_active: bool, actor: User, ip_address: str | None = None
    ) -> Policy:
        policy = self.get_policy(policy_id)
        policy.is_active = is_active
        self.audit.record(
            user_id=actor.id,
            action="POLICY_STATUS_CHANGED",
            entity_type="Policy",
            entity_id=policy.id,
            details={"is_active": is_active},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(policy)
        return policy

    def assign_policy_to_customer(
        self,
        payload: CustomerPolicyCreate,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> CustomerPolicy:
        customer = self.user_repo.get_by_id(payload.customer_id)
        if not customer:
            raise NotFoundError(f"Customer with ID {payload.customer_id} was not found.")
        if customer.role != UserRole.CUSTOMER:
            raise BusinessRuleError("Policies can only be issued to users with CUSTOMER role.")
        if not customer.is_active:
            raise BusinessRuleError("Cannot issue a policy to an inactive customer.")

        policy = self.get_policy(payload.policy_id)
        if not policy.is_active:
            raise BusinessRuleError("Cannot issue an inactive policy product.")

        expiry_date: date = (
            payload.expiry_date
            if payload.expiry_date is not None
            else payload.start_date + timedelta(days=policy.duration_days)
        )
        if expiry_date < payload.start_date:
            raise BusinessRuleError("expiry_date cannot be earlier than start_date.")

        policy_number = f"POL-{payload.start_date.strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}"
        cp = CustomerPolicy(
            policy_number=policy_number,
            customer_id=customer.id,
            policy_id=policy.id,
            start_date=payload.start_date,
            expiry_date=expiry_date,
            custom_coverage_limit=payload.custom_coverage_limit,
            status=CustomerPolicyStatus.ACTIVE,
        )
        self.cp_repo.add(cp)
        self.audit.record(
            user_id=actor.id,
            action="CUSTOMER_POLICY_ISSUED",
            entity_type="CustomerPolicy",
            entity_id=cp.id,
            details={
                "policy_number": cp.policy_number,
                "customer_id": customer.id,
                "policy_id": policy.id,
            },
            ip_address=ip_address,
        )
        self.db.commit()
        return self.get_customer_policy(cp.id, actor=actor)

    def list_customer_policies(
        self,
        *,
        actor: User,
        customer_id: int | None = None,
        status: CustomerPolicyStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        target_customer_id = customer_id
        if actor.role == UserRole.CUSTOMER:
            target_customer_id = actor.id

        items, total = self.cp_repo.list_customer_policies(
            customer_id=target_customer_id,
            status=status,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }

    def get_customer_policy(self, customer_policy_id: int, *, actor: User) -> CustomerPolicy:
        cp = self.cp_repo.get_by_id(customer_policy_id)
        if not cp:
            raise NotFoundError(f"Customer policy with ID {customer_policy_id} was not found.")
        if actor.role == UserRole.CUSTOMER and cp.customer_id != actor.id:
            raise PermissionDeniedError("You are not authorized to view this customer policy.")
        return cp

    def update_customer_policy_status(
        self,
        customer_policy_id: int,
        *,
        status: CustomerPolicyStatus,
        actor: User,
        ip_address: str | None = None,
    ) -> CustomerPolicy:
        cp = self.get_customer_policy(customer_policy_id, actor=actor)
        old_status = cp.status
        cp.status = status
        self.audit.record(
            user_id=actor.id,
            action="CUSTOMER_POLICY_STATUS_CHANGED",
            entity_type="CustomerPolicy",
            entity_id=cp.id,
            details={"from_status": old_status.value, "to_status": status.value},
            ip_address=ip_address,
        )
        self.db.commit()
        return self.get_customer_policy(cp.id, actor=actor)
