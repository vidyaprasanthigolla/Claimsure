from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import ClaimStatus, ClaimType


class EligibilityRuleOutcome(BaseModel):
    rule: str
    passed: bool
    message: str


class EligibilityCheckResult(BaseModel):
    eligible: bool
    checked_at: datetime
    outcomes: list[EligibilityRuleOutcome]


class ClaimCreate(BaseModel):
    customer_policy_id: int = Field(gt=0)
    claim_type: ClaimType
    title: str | None = Field(default=None, min_length=3, max_length=200)
    incident_location: str | None = Field(default=None, min_length=2, max_length=255)
    claimed_amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    incident_date: date
    description: str = Field(min_length=10, max_length=4000)
    submit_immediately: bool = True

    @field_validator("incident_date")
    @classmethod
    def incident_not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("incident_date cannot be in the future.")
        return value


class ClaimUpdate(BaseModel):
    claim_type: ClaimType | None = None
    title: str | None = Field(default=None, min_length=3, max_length=200)
    incident_location: str | None = Field(default=None, min_length=2, max_length=255)
    claimed_amount: Decimal | None = Field(
        default=None, gt=Decimal("0"), max_digits=12, decimal_places=2
    )
    incident_date: date | None = None
    description: str | None = Field(default=None, min_length=10, max_length=4000)

    @field_validator("incident_date")
    @classmethod
    def incident_not_in_future(cls, value: date | None) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("incident_date cannot be in the future.")
        return value


class ClaimDecision(BaseModel):
    """Reviewer/Admin decision schema enforcing mandatory rejection reasons."""

    decision: ClaimStatus
    approved_amount: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=12, decimal_places=2
    )
    reviewer_notes: str | None = Field(default=None, max_length=2000)
    rejection_reason: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_decision_fields(self) -> ClaimDecision:
        allowed_decisions = {
            ClaimStatus.UNDER_REVIEW,
            ClaimStatus.ADDITIONAL_INFO_REQUIRED,
            ClaimStatus.APPROVED,
            ClaimStatus.REJECTED,
        }
        if self.decision not in allowed_decisions:
            raise ValueError(
                f"decision must be one of: {', '.join(s.value for s in sorted(allowed_decisions, key=lambda x: x.value))}"
            )
        if self.decision == ClaimStatus.REJECTED and (
            not self.rejection_reason or not self.rejection_reason.strip()
        ):
            raise ValueError("rejection_reason is mandatory when rejecting a claim.")
        if self.decision == ClaimStatus.ADDITIONAL_INFO_REQUIRED and (
            not self.reviewer_notes or not self.reviewer_notes.strip()
        ):
            raise ValueError(
                "reviewer_notes is mandatory when requesting additional information."
            )
        return self


class ClaimResubmit(BaseModel):
    claimed_amount: Decimal | None = Field(
        default=None, gt=Decimal("0"), max_digits=12, decimal_places=2
    )
    description: str | None = Field(default=None, min_length=10, max_length=4000)
    comment: str | None = Field(default=None, max_length=1000)


class ClaimReconsider(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)


class ClaimHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    changed_by_id: int
    from_status: str | None
    to_status: str
    action: str
    comment: str | None
    created_at: datetime


class ClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_number: str
    customer_id: int
    customer_policy_id: int
    assigned_reviewer_id: int | None
    claim_type: ClaimType
    title: str | None
    incident_location: str | None
    claimed_amount: Decimal
    approved_amount: Decimal | None
    incident_date: date
    description: str
    status: ClaimStatus
    eligibility_passed: bool
    eligibility_summary: dict[str, Any] | None
    reviewer_notes: str | None
    rejection_reason: str | None
    submitted_at: datetime | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime
