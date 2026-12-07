from typing import Protocol
from uuid import UUID

from ai_agent_platform.domain.models.prompt import Prompt


class PromptRepository(Protocol):
    def save(self, prompt: Prompt) -> None: ...

    def get(self, prompt_id: UUID) -> Prompt: ...

    def list(self) -> list[Prompt]: ...

    def delete(self, prompt_id: UUID) -> None: ...
