from pydantic import BaseModel

from ai_agent_platform.schemas.common import TextStr


class ChatRequest(BaseModel):
    message: TextStr


class ChatResponse(BaseModel):
    response: str
