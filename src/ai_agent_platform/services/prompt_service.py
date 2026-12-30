from uuid import UUID, uuid4

from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository


class PromptService:
    def __init__(self, repository: PromptRepository) -> None:
        self._repository = repository

    def create(self, name: str, content: str) -> Prompt:
        prompt = Prompt(id=uuid4(), name=name, content=content)
        self._repository.save(prompt)
        return prompt

    def update(self, prompt_id: UUID, name: str, content: str) -> Prompt:
        prompt = Prompt(id=prompt_id, name=name, content=content)
        self._repository.update(prompt)
        return prompt

    def get(self, prompt_id: UUID) -> Prompt:
        return self._repository.get(prompt_id)

    def list(self) -> list[Prompt]:
        return self._repository.list()

    def delete(self, prompt_id: UUID) -> None:
        self._repository.delete(prompt_id)
