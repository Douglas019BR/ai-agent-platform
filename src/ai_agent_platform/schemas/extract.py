from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from ai_agent_platform.schemas.common import NonBlankStr


class ExtractRequest(BaseModel):
    text: NonBlankStr


class ExtractedTicket(BaseModel):
    title: str = Field(min_length=1)
    priority: Literal["baixa", "media", "alta"]
    deadline: date | None
    tags: list[str]


class ExtractResponse(BaseModel):
    ticket: ExtractedTicket
