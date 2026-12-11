from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClaimAssignRequest(BaseModel):
    claim_id: int = Field(gt=0)
    reviewer_id: int = Field(gt=0)
    notes: str | None = Field(default=None, max_length=1000)


class ClaimAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    reviewer_id: int
    assigned_by_id: int
    notes: str | None
    is_active: bool
    assigned_at: datetime
    unassigned_at: datetime | None
