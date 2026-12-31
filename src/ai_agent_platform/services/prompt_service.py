from typing import Any, cast
from uuid import UUID, uuid4

from pydantic import ValidationError

from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.errors import PromptInputValidationError


class PromptService:
    def __init__(self, repository: PromptRepository) -> None:
        self._repository = repository

    @staticmethod
    def _build_prompt(prompt_id: UUID, name: str, content: str) -> Prompt:
        try:
            return Prompt(id=prompt_id, name=name, content=content)
        except ValidationError as exc:
            raise PromptInputValidationError(
                cast(list[dict[str, Any]], exc.errors())
            ) from None

    def create(self, name: str, content: str) -> Prompt:
        prompt = self._build_prompt(uuid4(), name, content)
        self._repository.save(prompt)
        return prompt

    def update(self, prompt_id: UUID, name: str, content: str) -> Prompt:
        prompt = self._build_prompt(prompt_id, name, content)
        self._repository.update(prompt)
        return prompt

    def get(self, prompt_id: UUID) -> Prompt:
        return self._repository.get(prompt_id)

    def list(self) -> list[Prompt]:
        return self._repository.list()

    def delete(self, prompt_id: UUID) -> None:
        self._repository.delete(prompt_id)
