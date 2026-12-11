from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.claim import Claim
from app.models.enums import ClaimType, CustomerPolicyStatus
from app.models.policy import CustomerPolicy
from app.repositories.claim_repo import ClaimRepository
from app.repositories.document_repo import DocumentRepository
from app.schemas.claim import EligibilityCheckResult, EligibilityRuleOutcome


class EligibilityService:
    """
    Evaluates configurable demonstration eligibility rules for a claim.

    Passing eligibility checks verifies baseline policy rules but NEVER
    automatically approves a claim. Final decisions remain with reviewers/admins.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.claim_repo = ClaimRepository(db)
        self.doc_repo = DocumentRepository(db)

    def evaluate(
        self,
        *,
        customer_id: int,
        customer_policy: CustomerPolicy,
        claim_type: ClaimType,
        claimed_amount: Decimal,
        incident_date: date,
        claim_id: int | None = None,
    ) -> EligibilityCheckResult:
        policy = customer_policy.policy
        rules = policy.eligibility_rules or {}
        outcomes: list[EligibilityRuleOutcome] = []

        # Rule 1: Policy ownership
        owns_policy = customer_policy.customer_id == customer_id
        outcomes.append(
            EligibilityRuleOutcome(
                rule="POLICY_OWNERSHIP",
                passed=owns_policy,
                message=(
                    "Customer owns the selected policy."
                    if owns_policy
                    else "Policy does not belong to the submitting customer."
                ),
            )
        )

        # Rule 2: Active policy & customer enrollment
        is_active = (
            policy.is_active and customer_policy.status == CustomerPolicyStatus.ACTIVE
        )
        outcomes.append(
            EligibilityRuleOutcome(
                rule="POLICY_ACTIVE",
                passed=is_active,
                message=(
                    "Master policy and customer policy are active."
                    if is_active
                    else f"Policy is not active (product_active={policy.is_active}, enrollment_status={customer_policy.status.value})."
                ),
            )
        )

        # Rule 3: Incident date within validity period
        within_dates = (
            customer_policy.start_date <= incident_date <= customer_policy.expiry_date
        )
        outcomes.append(
            EligibilityRuleOutcome(
                rule="INCIDENT_WITHIN_POLICY_DATES",
                passed=within_dates,
                message=(
                    "Incident date falls within policy validity period."
                    if within_dates
                    else f"Incident date {incident_date} is outside policy validity ({customer_policy.start_date} to {customer_policy.expiry_date})."
                ),
            )
        )

        # Rule 4: Claim type permitted by policy
        allowed_types = policy.allowed_claim_types or []
        type_allowed = claim_type.value in allowed_types
        outcomes.append(
            EligibilityRuleOutcome(
                rule="ALLOWED_CLAIM_TYPE",
                passed=type_allowed,
                message=(
                    f"Claim type {claim_type.value} is covered by this policy."
                    if type_allowed
                    else f"Claim type {claim_type.value} is not allowed under policy {policy.policy_code}."
                ),
            )
        )

        # Rule 5: Claimed amount within effective coverage limit
        coverage_limit = customer_policy.effective_coverage_limit
        within_limit = claimed_amount <= coverage_limit
        outcomes.append(
            EligibilityRuleOutcome(
                rule="WITHIN_COVERAGE_LIMIT",
                passed=within_limit,
                message=(
                    f"Claimed amount {claimed_amount} is within coverage limit {coverage_limit}."
                    if within_limit
                    else f"Claimed amount {claimed_amount} exceeds coverage limit {coverage_limit}."
                ),
            )
        )

        # Rule 6: Configurable waiting period (min_days_active)
        min_days_active = int(rules.get("min_days_active", 0) or 0)
        days_since_start = (incident_date - customer_policy.start_date).days
        meets_waiting = days_since_start >= min_days_active
        outcomes.append(
            EligibilityRuleOutcome(
                rule="MIN_DAYS_ACTIVE",
                passed=meets_waiting,
                message=(
                    f"Policy active duration ({days_since_start} days) meets minimum ({min_days_active} days)."
                    if meets_waiting
                    else f"Policy must be active at least {min_days_active} days before incident (was {days_since_start} days)."
                ),
            )
        )

        # Rule 7: Configurable max_claims_per_policy
        max_claims = rules.get("max_claims_per_policy")
        if max_claims is not None:
            existing_count = self.claim_repo.count_claims_for_customer_policy(
                customer_policy.id, exclude_claim_id=claim_id
            )
            under_max = existing_count < int(max_claims)
            outcomes.append(
                EligibilityRuleOutcome(
                    rule="MAX_CLAIMS_PER_POLICY",
                    passed=under_max,
                    message=(
                        f"Existing non-cancelled claims ({existing_count}) below limit ({max_claims})."
                        if under_max
                        else f"Maximum claims limit ({max_claims}) reached for this customer policy."
                    ),
                )
            )

        # Rule 8: Configurable require_documents
        if rules.get("require_documents"):
            doc_count = self.doc_repo.count_for_claim(claim_id) if claim_id else 0
            has_docs = doc_count > 0
            outcomes.append(
                EligibilityRuleOutcome(
                    rule="REQUIRE_SUPPORTING_DOCUMENTS",
                    passed=has_docs,
                    message=(
                        f"Found {doc_count} supporting document(s)."
                        if has_docs
                        else "At least one supporting document is required by this policy."
                    ),
                )
            )

        all_passed = all(outcome.passed for outcome in outcomes)
        return EligibilityCheckResult(
            eligible=all_passed,
            checked_at=datetime.now(timezone.utc),
            outcomes=outcomes,
        )

    def evaluate_claim(self, claim: Claim) -> EligibilityCheckResult:
        return self.evaluate(
            customer_id=claim.customer_id,
            customer_policy=claim.customer_policy,
            claim_type=claim.claim_type,
            claimed_amount=claim.claimed_amount,
            incident_date=claim.incident_date,
            claim_id=claim.id,
        )
