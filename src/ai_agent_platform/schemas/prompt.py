from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from ai_agent_platform.schemas.common import NonBlankStr


class PromptCreateRequest(BaseModel):
    name: NonBlankStr
    content: NonBlankStr


class PromptResponse(BaseModel):
    id: UUID
    name: str
    content: str
    deleted_at: datetime | None = None
