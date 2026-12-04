from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from ai_agent_platform.schemas.common import IdentifierStr, NonBlankStr

FieldType = Literal["string", "int", "float", "bool", "date"]


class ExtractRequest(BaseModel):
    text: NonBlankStr
    fields: dict[IdentifierStr, FieldType] | None = Field(
        default=None, min_length=1, max_length=3
    )


class ExtractedTicket(BaseModel):
    title: str = Field(min_length=1)
    priority: Literal["baixa", "media", "alta"]
    deadline: date | None
    tags: list[str]
