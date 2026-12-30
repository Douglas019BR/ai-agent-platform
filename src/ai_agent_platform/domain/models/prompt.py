from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field


def _no_slash(value: str) -> str:
    if "/" in value:
        raise ValueError("nome não pode conter '/'")
    return value


class Prompt(BaseModel):
    id: UUID
    name: Annotated[str, Field(min_length=1), AfterValidator(_no_slash)]
    content: str = Field(min_length=1)
    deleted_at: datetime | None = None
