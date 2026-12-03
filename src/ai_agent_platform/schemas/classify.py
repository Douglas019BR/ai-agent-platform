from pydantic import BaseModel, Field

from ai_agent_platform.schemas.common import NonBlankStr


class ClassifyRequest(BaseModel):
    text: NonBlankStr
    labels: list[NonBlankStr] = Field(min_length=1)


class ClassifyResponse(BaseModel):
    label: str
