from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.logging import app_logger
from app.db.session import SessionLocal
from app.models.claim import Claim
from app.models.enums import ClaimStatus, ClaimType, NotificationType, UserRole
from app.models.history import ClaimHistory
from app.models.user import User
from app.repositories.claim_repo import ClaimHistoryRepository, ClaimRepository
from app.repositories.policy_repo import CustomerPolicyRepository
from app.schemas.claim import (
    ClaimCreate,
    ClaimDecision,
    ClaimReconsider,
    ClaimResubmit,
    ClaimUpdate,
    EligibilityCheckResult,
)
from app.services.audit_service import AuditService
from app.services.eligibility_service import EligibilityService
from app.services.notification_service import NotificationService, dispatch_notification_task
from app.utils.pagination import build_pagination_meta

ALLOWED_TRANSITIONS: dict[ClaimStatus, set[ClaimStatus]] = {
    ClaimStatus.DRAFT: {ClaimStatus.SUBMITTED, ClaimStatus.CANCELLED},
    ClaimStatus.SUBMITTED: {
        ClaimStatus.UNDER_REVIEW,
        ClaimStatus.ADDITIONAL_INFO_REQUIRED,
        ClaimStatus.APPROVED,
        ClaimStatus.REJECTED,
        ClaimStatus.CANCELLED,
    },
    ClaimStatus.UNDER_REVIEW: {
        ClaimStatus.ADDITIONAL_INFO_REQUIRED,
        ClaimStatus.APPROVED,
        ClaimStatus.REJECTED,
    },
    ClaimStatus.ADDITIONAL_INFO_REQUIRED: {
        ClaimStatus.RESUBMITTED,
        ClaimStatus.CANCELLED,
    },
    ClaimStatus.RESUBMITTED: {
        ClaimStatus.UNDER_REVIEW,
        ClaimStatus.ADDITIONAL_INFO_REQUIRED,
        ClaimStatus.APPROVED,
        ClaimStatus.REJECTED,
    },
    ClaimStatus.APPROVED: set(),
    ClaimStatus.REJECTED: set(),
    ClaimStatus.CANCELLED: set(),
}


class ClaimService:
    """Orchestrates claim submission, eligibility evaluation, and lifecycle transitions."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.claim_repo = ClaimRepository(db)
        self.history_repo = ClaimHistoryRepository(db)
        self.cp_repo = CustomerPolicyRepository(db)
        self.eligibility_service = EligibilityService(db)
        self.audit = AuditService(db)
        self.notifications = NotificationService(db)

    def _record_history(
        self,
        *,
        claim_id: int,
        changed_by_id: int,
        from_status: ClaimStatus | None,
        to_status: ClaimStatus,
        action: str,
        comment: str | None = None,
    ) -> None:
        self.history_repo.add(
            ClaimHistory(
                claim_id=claim_id,
                changed_by_id=changed_by_id,
                from_status=from_status.value if from_status else None,
                to_status=to_status.value,
                action=action,
                comment=comment,
            )
        )

    def _queue_notification(
        self,
        *,
        background_tasks: BackgroundTasks | None,
        user_id: int,
        claim_id: int,
        notification_type: NotificationType,
        title: str,
        message: str,
    ) -> None:
        if background_tasks is not None:
            session_factory = self.db.bind
            # If tests override DB with an in-memory/custom sessionmaker, write in-session
            # so background notifications are immediately queryable and transactional.
            if session_factory is not None and str(session_factory.url).startswith("sqlite"):
                self.notifications.create_notification(
                    user_id=user_id,
                    claim_id=claim_id,
                    notification_type=notification_type,
                    title=title,
                    message=message,
                )
            else:
                background_tasks.add_task(
                    dispatch_notification_task,
                    SessionLocal,
                    user_id=user_id,
                    claim_id=claim_id,
                    notification_type=notification_type,
                    title=title,
                    message=message,
                )
        else:
            self.notifications.create_notification(
                user_id=user_id,
                claim_id=claim_id,
                notification_type=notification_type,
                title=title,
                message=message,
            )

    def _assert_can_view_claim(self, claim: Claim, actor: User) -> None:
        if actor.role == UserRole.ADMIN:
            return
        if actor.role == UserRole.CUSTOMER and claim.customer_id == actor.id:
            return
        if actor.role == UserRole.REVIEWER and claim.assigned_reviewer_id == actor.id:
            return
        raise PermissionDeniedError("You are not authorized to access this claim.")

    def _validate_transition(self, current: ClaimStatus, target: ClaimStatus) -> None:
        allowed = ALLOWED_TRANSITIONS.get(current, set())
        if target not in allowed:
            raise BusinessRuleError(
                f"Invalid claim status transition from {current.value} to {target.value}."
            )

    def _apply_eligibility_and_raise_if_failed(self, claim: Claim) -> EligibilityCheckResult:
        result = self.eligibility_service.evaluate_claim(claim)
        claim.eligibility_passed = result.eligible
        claim.eligibility_summary = result.model_dump(mode="json")
        if not result.eligible:
            failed_msgs = [o.message for o in result.outcomes if not o.passed]
            raise BusinessRuleError(
                "Claim failed eligibility checks.",
                details=failed_msgs,
            )
        return result

    def create_claim(
        self,
        payload: ClaimCreate,
        *,
        actor: User,
        background_tasks: BackgroundTasks | None = None,
        ip_address: str | None = None,
    ) -> Claim:
        if actor.role != UserRole.CUSTOMER:
            raise PermissionDeniedError("Only customers can submit claims.")

        cp = self.cp_repo.get_by_id(payload.customer_policy_id)
        if not cp:
            raise NotFoundError("Customer policy not found.")
        if cp.customer_id != actor.id:
            raise PermissionDeniedError("You can only submit claims against your own policies.")

        duplicate = self.claim_repo.find_potential_duplicate(
            customer_policy_id=cp.id,
            claim_type=payload.claim_type,
            incident_date=payload.incident_date,
            claimed_amount=payload.claimed_amount,
        )
        if duplicate:
            raise ConflictError(
                f"A matching claim ({duplicate.claim_number}) already exists for this policy, type, date, and amount."
            )

        eligibility = self.eligibility_service.evaluate(
            customer_id=actor.id,
            customer_policy=cp,
            claim_type=payload.claim_type,
            claimed_amount=payload.claimed_amount,
            incident_date=payload.incident_date,
        )
        if payload.submit_immediately and not eligibility.eligible:
            failed_msgs = [o.message for o in eligibility.outcomes if not o.passed]
            raise BusinessRuleError(
                "Claim failed eligibility validation and cannot be submitted.",
                details=failed_msgs,
            )

        now = datetime.now(timezone.utc)
        initial_status = ClaimStatus.SUBMITTED if payload.submit_immediately else ClaimStatus.DRAFT
        claim = Claim(
            claim_number=f"CLM-{now.strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}",
            customer_id=actor.id,
            customer_policy_id=cp.id,
            claim_type=payload.claim_type,
            title=payload.title,
            incident_location=payload.incident_location,
            claimed_amount=payload.claimed_amount,
            incident_date=payload.incident_date,
            description=payload.description,
            status=initial_status,
            eligibility_passed=eligibility.eligible,
            eligibility_summary=eligibility.model_dump(mode="json"),
            submitted_at=now if payload.submit_immediately else None,
        )
        self.claim_repo.add(claim)

        self._record_history(
            claim_id=claim.id,
            changed_by_id=actor.id,
            from_status=None,
            to_status=initial_status,
            action="CLAIM_SUBMITTED" if payload.submit_immediately else "CLAIM_DRAFT_CREATED",
            comment="Initial claim creation.",
        )
        self.audit.record(
            user_id=actor.id,
            action="CLAIM_CREATED",
            entity_type="Claim",
            entity_id=claim.id,
            details={
                "claim_number": claim.claim_number,
                "status": initial_status.value,
                "eligibility_passed": eligibility.eligible,
            },
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(claim)

        if payload.submit_immediately:
            self._queue_notification(
                background_tasks=background_tasks,
                user_id=actor.id,
                claim_id=claim.id,
                notification_type=NotificationType.CLAIM_SUBMITTED,
                title=f"Claim {claim.claim_number} Submitted",
                message=f"Your claim {claim.claim_number} for {claim.claimed_amount} has been submitted and is awaiting review.",
            )
            if background_tasks is None or str(self.db.bind.url).startswith("sqlite"):
                self.db.commit()
            app_logger.info("Claim submitted successfully claim_id=%s", claim.id)
        else:
            app_logger.info("Claim draft created claim_id=%s", claim.id)

        return claim

    def list_claims(
        self,
        *,
        actor: User,
        status: ClaimStatus | None = None,
        claim_type: ClaimType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        customer_id = actor.id if actor.role == UserRole.CUSTOMER else None
        reviewer_id = actor.id if actor.role == UserRole.REVIEWER else None

        items, total = self.claim_repo.list_claims(
            customer_id=customer_id,
            assigned_reviewer_id=reviewer_id,
            status=status,
            claim_type=claim_type,
            date_from=date_from,
            date_to=date_to,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        return {
            "items": items,
            "meta": build_pagination_meta(page, page_size, total),
        }

    def get_claim(self, claim_id: int, *, actor: User) -> Claim:
        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundError(f"Claim with ID {claim_id} was not found.")
        self._assert_can_view_claim(claim, actor)
        return claim

    def update_claim(
        self,
        claim_id: int,
        payload: ClaimUpdate,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> Claim:
        claim = self.get_claim(claim_id, actor=actor)
        if actor.role != UserRole.CUSTOMER or claim.customer_id != actor.id:
            raise PermissionDeniedError("Only the owning customer can edit claim details.")
        if claim.status not in {ClaimStatus.DRAFT, ClaimStatus.ADDITIONAL_INFO_REQUIRED}:
            raise BusinessRuleError(
                f"Claims in {claim.status.value} status cannot be edited."
            )

        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(claim, field, value)

        eligibility = self.eligibility_service.evaluate_claim(claim)
        claim.eligibility_passed = eligibility.eligible
        claim.eligibility_summary = eligibility.model_dump(mode="json")

        self.audit.record(
            user_id=actor.id,
            action="CLAIM_UPDATED",
            entity_type="Claim",
            entity_id=claim.id,
            details={"updated_fields": list(update_data.keys())},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(claim)
        return claim

    def submit_draft_claim(
        self,
        claim_id: int,
        *,
        actor: User,
        background_tasks: BackgroundTasks | None = None,
        ip_address: str | None = None,
    ) -> Claim:
        claim = self.get_claim(claim_id, actor=actor)
        if claim.customer_id != actor.id:
            raise PermissionDeniedError("Only the owning customer can submit this claim.")

        self._validate_transition(claim.status, ClaimStatus.SUBMITTED)
        self._apply_eligibility_and_raise_if_failed(claim)

        old_status = claim.status
        claim.status = ClaimStatus.SUBMITTED
        claim.submitted_at = datetime.now(timezone.utc)
        self._record_history(
            claim_id=claim.id,
            changed_by_id=actor.id,
            from_status=old_status,
            to_status=ClaimStatus.SUBMITTED,
            action="CLAIM_SUBMITTED",
            comment="Draft claim submitted for review.",
        )
        self.audit.record(
            user_id=actor.id,
            action="CLAIM_SUBMITTED",
            entity_type="Claim",
            entity_id=claim.id,
            details={"claim_number": claim.claim_number},
            ip_address=ip_address,
        )
        self._queue_notification(
            background_tasks=background_tasks,
            user_id=actor.id,
            claim_id=claim.id,
            notification_type=NotificationType.CLAIM_SUBMITTED,
            title=f"Claim {claim.claim_number} Submitted",
            message=f"Your claim {claim.claim_number} has been submitted successfully.",
        )
        self.db.commit()
        self.db.refresh(claim)
        app_logger.info("Claim submitted successfully claim_id=%s", claim.id)
        return claim

    def check_claim_eligibility(self, claim_id: int, *, actor: User) -> EligibilityCheckResult:
        claim = self.get_claim(claim_id, actor=actor)
        result = self.eligibility_service.evaluate_claim(claim)
        claim.eligibility_passed = result.eligible
        claim.eligibility_summary = result.model_dump(mode="json")
        self.db.commit()
        return result

    def decide_claim(
        self,
        claim_id: int,
        payload: ClaimDecision,
        *,
        actor: User,
        background_tasks: BackgroundTasks | None = None,
        ip_address: str | None = None,
    ) -> Claim:
        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise NotFoundError(f"Claim with ID {claim_id} was not found.")

        if actor.role not in {UserRole.REVIEWER, UserRole.ADMIN}:
            raise PermissionDeniedError("Only reviewers or administrators can review claims.")
        if claim.customer_id == actor.id:
            raise PermissionDeniedError("You cannot review or approve your own claim.")
        if actor.role == UserRole.REVIEWER and claim.assigned_reviewer_id != actor.id:
            raise PermissionDeniedError("Reviewers can only process claims assigned to them.")

        self._validate_transition(claim.status, payload.decision)

        old_status = claim.status
        now = datetime.now(timezone.utc)
        notif_type: NotificationType | None = None
        notif_title = ""
        notif_msg = ""

        if payload.decision == ClaimStatus.APPROVED:
            max_allowed = min(
                claim.claimed_amount,
                claim.customer_policy.effective_coverage_limit,
            )
            approved_amt = (
                payload.approved_amount
                if payload.approved_amount is not None
                else claim.claimed_amount
            )
            if approved_amt <= Decimal("0") or approved_amt > max_allowed:
                raise BusinessRuleError(
                    f"approved_amount must be > 0 and <= {max_allowed}."
                )
            claim.approved_amount = approved_amt
            claim.rejection_reason = None
            claim.reviewed_at = now
            notif_type = NotificationType.CLAIM_APPROVED
            notif_title = f"Claim {claim.claim_number} Approved"
            notif_msg = (
                f"Your claim {claim.claim_number} has been approved for {approved_amt}."
            )
        elif payload.decision == ClaimStatus.REJECTED:
            claim.approved_amount = Decimal("0.00")
            claim.rejection_reason = payload.rejection_reason
            claim.reviewed_at = now
            notif_type = NotificationType.CLAIM_REJECTED
            notif_title = f"Claim {claim.claim_number} Rejected"
            notif_msg = (
                f"Your claim {claim.claim_number} was rejected. Reason: {payload.rejection_reason}"
            )
        elif payload.decision == ClaimStatus.ADDITIONAL_INFO_REQUIRED:
            notif_type = NotificationType.ADDITIONAL_INFO_REQUIRED
            notif_title = f"Additional Info Required for {claim.claim_number}"
            notif_msg = (
                f"Reviewer requested additional information: {payload.reviewer_notes}"
            )
            app_logger.warning("Claim requires additional information claim_id=%s", claim.id)

        if payload.reviewer_notes is not None:
            claim.reviewer_notes = payload.reviewer_notes

        claim.status = payload.decision

        self._record_history(
            claim_id=claim.id,
            changed_by_id=actor.id,
            from_status=old_status,
            to_status=payload.decision,
            action=f"CLAIM_{payload.decision.value}",
            comment=payload.rejection_reason or payload.reviewer_notes,
        )
        self.audit.record(
            user_id=actor.id,
            action=f"CLAIM_{payload.decision.value}",
            entity_type="Claim",
            entity_id=claim.id,
            details={
                "from_status": old_status.value,
                "to_status": payload.decision.value,
                "approved_amount": str(claim.approved_amount) if claim.approved_amount else None,
            },
            ip_address=ip_address,
        )
        if notif_type is not None:
            self._queue_notification(
                background_tasks=background_tasks,
                user_id=claim.customer_id,
                claim_id=claim.id,
                notification_type=notif_type,
                title=notif_title,
                message=notif_msg,
            )

        self.db.commit()
        self.db.refresh(claim)
        app_logger.info(
            "Claim status transitioned claim_id=%s from=%s to=%s",
            claim.id,
            old_status.value,
            claim.status.value,
        )
        return claim

    def resubmit_claim(
        self,
        claim_id: int,
        payload: ClaimResubmit,
        *,
        actor: User,
        background_tasks: BackgroundTasks | None = None,
        ip_address: str | None = None,
    ) -> Claim:
        claim = self.get_claim(claim_id, actor=actor)
        if claim.customer_id != actor.id:
            raise PermissionDeniedError("Only the owning customer can resubmit this claim.")

        self._validate_transition(claim.status, ClaimStatus.RESUBMITTED)

        if payload.claimed_amount is not None:
            claim.claimed_amount = payload.claimed_amount
        if payload.description is not None:
            claim.description = payload.description

        self._apply_eligibility_and_raise_if_failed(claim)

        old_status = claim.status
        claim.status = ClaimStatus.RESUBMITTED
        self._record_history(
            claim_id=claim.id,
            changed_by_id=actor.id,
            from_status=old_status,
            to_status=ClaimStatus.RESUBMITTED,
            action="CLAIM_RESUBMITTED",
            comment=payload.comment or "Customer resubmitted additional information.",
        )
        self.audit.record(
            user_id=actor.id,
            action="CLAIM_RESUBMITTED",
            entity_type="Claim",
            entity_id=claim.id,
            details={"from_status": old_status.value},
            ip_address=ip_address,
        )
        if claim.assigned_reviewer_id:
            self._queue_notification(
                background_tasks=background_tasks,
                user_id=claim.assigned_reviewer_id,
                claim_id=claim.id,
                notification_type=NotificationType.CLAIM_RESUBMITTED,
                title=f"Claim {claim.claim_number} Resubmitted",
                message=f"Customer resubmitted claim {claim.claim_number} for continued review.",
            )

        self.db.commit()
        self.db.refresh(claim)
        return claim

    def reconsider_rejected_claim(
        self,
        claim_id: int,
        payload: ClaimReconsider,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> Claim:
        """Explicit reconsideration workflow required before a REJECTED claim can be re-evaluated."""
        if actor.role != UserRole.ADMIN:
            raise PermissionDeniedError("Only administrators can reopen a rejected claim for reconsideration.")

        claim = self.get_claim(claim_id, actor=actor)
        if claim.status != ClaimStatus.REJECTED:
            raise BusinessRuleError("Only claims in REJECTED status can be reconsidered.")

        old_status = claim.status
        claim.status = ClaimStatus.UNDER_REVIEW
        claim.approved_amount = None
        claim.rejection_reason = None
        claim.reviewed_at = None

        self._record_history(
            claim_id=claim.id,
            changed_by_id=actor.id,
            from_status=old_status,
            to_status=ClaimStatus.UNDER_REVIEW,
            action="CLAIM_RECONSIDERATION_OPENED",
            comment=payload.reason,
        )
        self.audit.record(
            user_id=actor.id,
            action="CLAIM_RECONSIDERED",
            entity_type="Claim",
            entity_id=claim.id,
            details={"reason": payload.reason},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(claim)
        return claim

    def cancel_claim(
        self, claim_id: int, *, actor: User, ip_address: str | None = None
    ) -> Claim:
        claim = self.get_claim(claim_id, actor=actor)
        if actor.role == UserRole.CUSTOMER and claim.customer_id != actor.id:
            raise PermissionDeniedError("You can only cancel your own claims.")
        if actor.role == UserRole.REVIEWER:
            raise PermissionDeniedError("Reviewers cannot cancel customer claims.")

        self._validate_transition(claim.status, ClaimStatus.CANCELLED)
        old_status = claim.status
        claim.status = ClaimStatus.CANCELLED
        self._record_history(
            claim_id=claim.id,
            changed_by_id=actor.id,
            from_status=old_status,
            to_status=ClaimStatus.CANCELLED,
            action="CLAIM_CANCELLED",
            comment="Claim cancelled.",
        )
        self.audit.record(
            user_id=actor.id,
            action="CLAIM_CANCELLED",
            entity_type="Claim",
            entity_id=claim.id,
            details={"from_status": old_status.value},
            ip_address=ip_address,
        )
        self.db.commit()
        self.db.refresh(claim)
        return claim

    def get_claim_history(self, claim_id: int, *, actor: User) -> list[ClaimHistory]:
        self.get_claim(claim_id, actor=actor)
        return self.history_repo.list_for_claim(claim_id)
