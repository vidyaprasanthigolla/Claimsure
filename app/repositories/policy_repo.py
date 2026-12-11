from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import CustomerPolicyStatus, PolicyCategory
from app.models.policy import CustomerPolicy, Policy


class PolicyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, policy_id: int) -> Policy | None:
        return self.db.get(Policy, policy_id)

    def get_by_code(self, policy_code: str) -> Policy | None:
        stmt = select(Policy).where(func.upper(Policy.policy_code) == policy_code.upper())
        return self.db.scalar(stmt)

    def list_policies(
        self,
        *,
        category: PolicyCategory | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Policy], int]:
        stmt = select(Policy)
        count_stmt = select(func.count(Policy.id))

        filters = []
        if category is not None:
            filters.append(Policy.category == category)
        if is_active is not None:
            filters.append(Policy.is_active == is_active)
        if search:
            pattern = f"%{search.strip()}%"
            filters.append(or_(Policy.policy_code.ilike(pattern), Policy.name.ilike(pattern)))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0
        stmt = (
            stmt.order_by(Policy.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).all()), total

    def add(self, policy: Policy) -> Policy:
        self.db.add(policy)
        self.db.flush()
        return policy


class CustomerPolicyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, customer_policy_id: int) -> CustomerPolicy | None:
        stmt = (
            select(CustomerPolicy)
            .options(joinedload(CustomerPolicy.policy))
            .where(CustomerPolicy.id == customer_policy_id)
        )
        return self.db.scalar(stmt)

    def get_by_policy_number(self, policy_number: str) -> CustomerPolicy | None:
        stmt = select(CustomerPolicy).where(CustomerPolicy.policy_number == policy_number)
        return self.db.scalar(stmt)

    def list_customer_policies(
        self,
        *,
        customer_id: int | None = None,
        status: CustomerPolicyStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[CustomerPolicy], int]:
        stmt = select(CustomerPolicy).options(joinedload(CustomerPolicy.policy))
        count_stmt = select(func.count(CustomerPolicy.id))

        filters = []
        if customer_id is not None:
            filters.append(CustomerPolicy.customer_id == customer_id)
        if status is not None:
            filters.append(CustomerPolicy.status == status)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = self.db.scalar(count_stmt) or 0
        stmt = (
            stmt.order_by(CustomerPolicy.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).all()), total

    def add(self, customer_policy: CustomerPolicy) -> CustomerPolicy:
        self.db.add(customer_policy)
        self.db.flush()
        return customer_policy
