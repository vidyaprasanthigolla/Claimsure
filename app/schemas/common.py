from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginationMeta(BaseModel):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class PaginatedResponse(BaseModel, Generic[T]):
    """Consistent paginated list response envelope."""

    model_config = ConfigDict(from_attributes=True)

    items: list[T]
    meta: PaginationMeta


class MessageResponse(BaseModel):
    """Simple confirmation message response."""

    success: bool = True
    message: str
