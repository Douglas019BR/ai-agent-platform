from pydantic import BaseModel, Field

from ai_agent_platform.schemas.common import LabelStr, TextStr


class ClassifyRequest(BaseModel):
    text: TextStr
    labels: list[LabelStr] = Field(min_length=1, max_length=10)


class ClassifyResponse(BaseModel):
    label: str
