from typing import Literal

from pydantic import BaseModel, Field

from ai_agent_platform.schemas.common import IdentifierStr, TextStr

FieldType = Literal["string", "int", "float", "bool", "date"]


class ExtractRequest(BaseModel):
    text: TextStr
    fields: dict[IdentifierStr, FieldType] = Field(min_length=1, max_length=3)
