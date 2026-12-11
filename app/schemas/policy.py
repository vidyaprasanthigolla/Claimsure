from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import ClaimType, CustomerPolicyStatus, PolicyCategory


class EligibilityRulesConfig(BaseModel):
    """Configurable demonstration eligibility rules attached to a policy."""

    min_days_active: int = Field(default=0, ge=0, le=3650)
    max_claims_per_policy: int | None = Field(default=None, ge=1, le=1000)
    require_documents: bool = False


class PolicyBase(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    category: PolicyCategory
    description: str | None = Field(default=None, max_length=2000)
    coverage_limit: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    deductible_amount: Decimal = Field(
        default=Decimal("0.00"), ge=Decimal("0"), max_digits=12, decimal_places=2
    )
    premium_amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    duration_days: int = Field(default=365, ge=1, le=3650)
    allowed_claim_types: list[ClaimType] = Field(
        default_factory=lambda: [ClaimType.MEDICAL, ClaimType.ACCIDENT, ClaimType.OTHER]
    )
    eligibility_rules: EligibilityRulesConfig = Field(default_factory=EligibilityRulesConfig)

    @model_validator(mode="after")
    def validate_deductible_below_coverage(self) -> PolicyBase:
        if self.deductible_amount >= self.coverage_limit:
            raise ValueError("deductible_amount must be strictly less than coverage_limit.")
        if not self.allowed_claim_types:
            raise ValueError("allowed_claim_types must contain at least one claim type.")
        return self


class PolicyCreate(PolicyBase):
    policy_code: str = Field(min_length=3, max_length=50)
    is_active: bool = True

    @field_validator("policy_code")
    @classmethod
    def normalize_policy_code(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized.replace("-", "").replace("_", "").isalnum():
            raise ValueError("policy_code must be alphanumeric (hyphens/underscores allowed).")
        return normalized


class PolicyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=150)
    category: PolicyCategory | None = None
    description: str | None = Field(default=None, max_length=2000)
    coverage_limit: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=12, decimal_places=2)
    deductible_amount: Decimal | None = Field(
        default=None, ge=Decimal("0"), max_digits=12, decimal_places=2
    )
    premium_amount: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=12, decimal_places=2)
    duration_days: int | None = Field(default=None, ge=1, le=3650)
    allowed_claim_types: list[ClaimType] | None = None
    eligibility_rules: EligibilityRulesConfig | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_partial_amounts(self) -> PolicyUpdate:
        if (
            self.coverage_limit is not None
            and self.deductible_amount is not None
            and self.deductible_amount >= self.coverage_limit
        ):
            raise ValueError("deductible_amount must be strictly less than coverage_limit.")
        if self.allowed_claim_types is not None and len(self.allowed_claim_types) == 0:
            raise ValueError("allowed_claim_types cannot be empty.")
        return self


class PolicyStatusUpdate(BaseModel):
    is_active: bool


class PolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    policy_code: str
    name: str
    category: PolicyCategory
    description: str | None
    coverage_limit: Decimal
    deductible_amount: Decimal
    premium_amount: Decimal
    duration_days: int
    allowed_claim_types: list[str]
    eligibility_rules: dict[str, Any]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CustomerPolicyCreate(BaseModel):
    customer_id: int = Field(gt=0)
    policy_id: int = Field(gt=0)
    start_date: date
    expiry_date: date | None = None
    custom_coverage_limit: Decimal | None = Field(
        default=None, gt=Decimal("0"), max_digits=12, decimal_places=2
    )

    @model_validator(mode="after")
    def validate_dates(self) -> CustomerPolicyCreate:
        if self.expiry_date is not None and self.expiry_date < self.start_date:
            raise ValueError("expiry_date cannot be earlier than start_date.")
        return self


class CustomerPolicyStatusUpdate(BaseModel):
    status: CustomerPolicyStatus


class CustomerPolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    policy_number: str
    customer_id: int
    policy_id: int
    start_date: date
    expiry_date: date
    custom_coverage_limit: Decimal | None
    status: CustomerPolicyStatus
    created_at: datetime
    updated_at: datetime
    policy: PolicyResponse | None = None
