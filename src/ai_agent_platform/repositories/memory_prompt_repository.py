from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from ai_agent_platform.domain.errors import PromptNotFoundError
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository


def _utc_now() -> datetime:
    return datetime.now(UTC)


class InMemoryPromptRepository(PromptRepository):
    def __init__(self, clock: Callable[[], datetime] = _utc_now) -> None:
        self._items: dict[UUID, Prompt] = {}
        self._clock = clock

    def save(self, prompt: Prompt) -> None:
        self._items[prompt.id] = prompt.model_copy(update={"deleted_at": None})

    def get(self, prompt_id: UUID) -> Prompt:
        try:
            return self._items[prompt_id]
        except KeyError:
            raise PromptNotFoundError(prompt_id) from None

    def list(self) -> list[Prompt]:
        return [prompt for prompt in self._items.values() if prompt.deleted_at is None]

    def delete(self, prompt_id: UUID) -> None:
        prompt = self.get(prompt_id)
        if prompt.deleted_at is not None:
            raise PromptNotFoundError(prompt_id)
        self._items[prompt_id] = prompt.model_copy(update={"deleted_at": self._clock()})
