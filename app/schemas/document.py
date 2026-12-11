from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    uploaded_by_id: int
    original_filename: str
    stored_filename: str
    content_type: str
    file_extension: str
    file_size_bytes: int
    sha256_checksum: str
    document_type: str
    created_at: datetime
