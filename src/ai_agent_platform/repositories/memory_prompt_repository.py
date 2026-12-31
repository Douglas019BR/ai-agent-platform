from collections.abc import Callable
from datetime import UTC, datetime
from threading import Lock
from uuid import UUID

from ai_agent_platform.domain.errors import (
    DuplicatePromptNameError,
    PromptNotFoundError,
)
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository


def _utc_now() -> datetime:
    return datetime.now(UTC)


class InMemoryPromptRepository(PromptRepository):
    def __init__(self, clock: Callable[[], datetime] = _utc_now) -> None:
        self._items: dict[UUID, Prompt] = {}
        self._names: dict[str, UUID] = {}
        self._clock = clock
        self._lock = Lock()

    def save(self, prompt: Prompt) -> None:
        with self._lock:
            owner = self._names.get(prompt.name)
            if owner is not None and owner != prompt.id:
                raise DuplicatePromptNameError(prompt.name)
            existing = self._items.get(prompt.id)
            if (
                existing is not None
                and existing.name != prompt.name
                and self._names.get(existing.name) == prompt.id
            ):
                self._names.pop(existing.name, None)
            self._names[prompt.name] = prompt.id
            self._items[prompt.id] = prompt.model_copy(update={"deleted_at": None})

    def update(self, prompt: Prompt) -> None:
        with self._lock:
            existing = self._items.get(prompt.id)
            if existing is None or existing.deleted_at is not None:
                raise PromptNotFoundError(prompt.id)
            owner = self._names.get(prompt.name)
            if owner is not None and owner != prompt.id:
                raise DuplicatePromptNameError(prompt.name)
            if (
                existing.name != prompt.name
                and self._names.get(existing.name) == prompt.id
            ):
                self._names.pop(existing.name, None)
            self._names[prompt.name] = prompt.id
            self._items[prompt.id] = prompt.model_copy(update={"deleted_at": None})

    def get(self, prompt_id: UUID) -> Prompt:
        with self._lock:
            try:
                return self._items[prompt_id]
            except KeyError:
                raise PromptNotFoundError(prompt_id) from None

    def list(self) -> list[Prompt]:
        with self._lock:
            return [
                prompt for prompt in self._items.values() if prompt.deleted_at is None
            ]

    def delete(self, prompt_id: UUID) -> None:
        with self._lock:
            try:
                prompt = self._items[prompt_id]
            except KeyError:
                raise PromptNotFoundError(prompt_id) from None
            if prompt.deleted_at is not None:
                raise PromptNotFoundError(prompt_id)
            self._items[prompt_id] = prompt.model_copy(
                update={"deleted_at": self._clock()}
            )
            if self._names.get(prompt.name) == prompt.id:
                self._names.pop(prompt.name, None)
