from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class Prompt(BaseModel):
    id: UUID
    name: str = Field(min_length=1)
    content: str = Field(min_length=1)
    deleted_at: datetime | None = None
