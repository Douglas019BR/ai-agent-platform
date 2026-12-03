from pydantic import BaseModel

from ai_agent_platform.schemas.common import NonBlankStr


class ChatRequest(BaseModel):
    message: NonBlankStr


class ChatResponse(BaseModel):
    response: str
