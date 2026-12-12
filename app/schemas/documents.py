from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    page_count: int
    metadata: dict[str, Any] = Field(validation_alias="pdf_metadata")
    status: str
    error_message: str | None
    created_at: datetime
