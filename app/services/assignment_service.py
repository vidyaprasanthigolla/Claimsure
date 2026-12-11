from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError, PermissionDeniedError
from app.core.logging import app_logger
from app.models.assignment import ClaimAssignment
from app.models.claim import Claim
from app.models.enums import ClaimStatus, NotificationType, UserRole
from app.models.history import ClaimHistory
from app.models.user import User
from app.repositories.assignment_repo import AssignmentRepository
from app.repositories.claim_repo import ClaimHistoryRepository, ClaimRepository
from app.repositories.user_repo import UserRepository
from app.schemas.assignment import ClaimAssignRequest
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.pagination import build_pagination_meta


class AssignmentService:
    """Manages reviewer assignment and reassignment workflows for claims."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.assignment_repo = AssignmentRepository(db)
        self.claim_repo = ClaimRepository(db)
        self.history_repo = ClaimHistoryRepository(db)
        self.user_repo = UserRepository(db)
        self.audit = AuditService(db)
        self.notifications = NotificationService(db)

    def assign_claim(
        self,
        payload: ClaimAssignRequest,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> ClaimAssignment:
        if actor.role != UserRole.ADMIN:
            raise PermissionDeniedError("Only administrators can assign claims to reviewers.")

        claim = self.claim_repo.get_by_id(payload.claim_id)
        if not claim:
            raise NotFoundError(f"Claim with ID {payload.claim_id} was not found.")

        if claim.status in {ClaimStatus.DRAFT, ClaimStatus.APPROVED, ClaimStatus.REJECTED, ClaimStatus.CANCELLED}:
            raise BusinessRuleError(
                f"Cannot assign a claim currently in {claim.status.value} status."
            )

        reviewer = self.user_repo.get_by_id(payload.reviewer_id)
        if not reviewer:
            raise NotFoundError(f"Reviewer with ID {payload.reviewer_id} was not found.")
        if reviewer.role != UserRole.REVIEWER or not reviewer.is_active:
            raise BusinessRuleError("Target user must be an active REVIEWER.")
        if reviewer.id == claim.customer_id:
            raise BusinessRuleError("Claim cannot be assigned to its own customer.")

        now = datetime.now(timezone.utc)
        existing_active = self.assignment_repo.get_active_for_claim(claim.id)
        action_name = "CLAIM_ASSIGNED"
        if existing_active:
            if existing_active.reviewer_id == reviewer.id:
                raise BusinessRuleError("Claim is already assigned to this reviewer.")
            existing_active.is_active = False
            existing_active.unassigned_at = now
            action_name = "CLAIM_REASSIGNED"

        assignment = ClaimAssignment(
            claim_id=claim.id,
            reviewer_id=reviewer.id,
            assigned_by_id=actor.id,
            notes=payload.notes,
            is_active=True,
            assigned_at=now,
        )
        self.assignment_repo.add(assignment)

        old_status = claim.status
        claim.assigned_reviewer_id = reviewer.id
        if claim.status in {ClaimStatus.SUBMITTED, ClaimStatus.RESUBMITTED}:
            claim.status = ClaimStatus.UNDER_REVIEW

        self.history_repo.add(
            ClaimHistory(
                claim_id=claim.id,
                changed_by_id=actor.id,
                from_status=old_status.value,
                to_status=claim.status.value,
                action=action_name,
                comment=f"Assigned to reviewer ID {reviewer.id}. {payload.notes or ''}".strip(),
            )
        )
        self.audit.record(
            user_id=actor.id,
            action=action_name,
            entity_type="ClaimAssignment",
            entity_id=assignment.id,
            details={"claim_id": claim.id, "reviewer_id": reviewer.id},
            ip_address=ip_address,
        )
        self.notifications.create_notification(
            user_id=reviewer.id,
            claim_id=claim.id,
            notification_type=NotificationType.REVIEWER_ASSIGNED,
            title=f"New Claim Assigned: {claim.claim_number}",
            message=f"Claim {claim.claim_number} has been assigned to you for review.",
        )

        self.db.commit()
        self.db.refresh(assignment)
        app_logger.info("Claim assigned claim_id=%s reviewer_id=%s", claim.id, reviewer.id)
        return assignment

    def list_my_assigned_claims(
        self,
        *,
        reviewer: User,
        status: ClaimStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        if reviewer.role not in {UserRole.REVIEWER, UserRole.ADMIN}:
            raise PermissionDeniedError("Only reviewers or admins can view reviewer queues.")
        items, total = self.claim_repo.list_claims(
            assigned_reviewer_id=reviewer.id,
            status=status,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }

    def list_assignment_history(self, claim_id: int, *, actor: User) -> list[ClaimAssignment]:
        claim: Claim | None = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundError(f"Claim with ID {claim_id} was not found.")
        if actor.role == UserRole.CUSTOMER and claim.customer_id != actor.id:
            raise PermissionDeniedError("You are not authorized to view this claim's assignments.")
        if actor.role == UserRole.REVIEWER and claim.assigned_reviewer_id != actor.id:
            raise PermissionDeniedError("You are not authorized to view this claim's assignments.")
        return self.assignment_repo.list_for_claim(claim_id)
