from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier
from uuid import uuid4

import pytest

from ai_agent_platform.domain.errors import DuplicatePromptNameError
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.repositories.memory_prompt_repository import (
    InMemoryPromptRepository,
)

_FIXED_NOW = datetime(2026, 12, 7, tzinfo=UTC)


def _repository() -> InMemoryPromptRepository:
    return InMemoryPromptRepository(clock=lambda: _FIXED_NOW)


def test_resurrection_does_not_remove_another_active_prompt_from_name_index() -> None:
    repository = _repository()
    first = Prompt(id=uuid4(), name="x", content="a")
    repository.save(first)
    repository.delete(first.id)
    second = Prompt(id=uuid4(), name="x", content="b")
    repository.save(second)
    repository.save(first.model_copy(update={"name": "y", "deleted_at": _FIXED_NOW}))
    with pytest.raises(DuplicatePromptNameError):
        repository.save(Prompt(id=uuid4(), name="x", content="c"))


def test_concurrent_update_and_delete_cannot_resurrect_deleted_prompt() -> None:
    for _ in range(50):
        repository = _repository()
        prompt = Prompt(id=uuid4(), name="resumo", content="a")
        repository.save(prompt)
        barrier = Barrier(2)

        def do_update(
            barrier: Barrier = barrier,
            repository: InMemoryPromptRepository = repository,
            prompt: Prompt = prompt,
        ) -> None:
            barrier.wait()
            try:
                repository.update(prompt.model_copy(update={"content": "b"}))
            except Exception:
                pass

        def do_delete(
            barrier: Barrier = barrier,
            repository: InMemoryPromptRepository = repository,
            prompt: Prompt = prompt,
        ) -> None:
            barrier.wait()
            repository.delete(prompt.id)

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(do_update),
                executor.submit(do_delete),
            ]
            for future in futures:
                future.result()

        assert repository.get(prompt.id).deleted_at is not None
        other = Prompt(id=uuid4(), name="resumo", content="c")
        repository.save(other)
        assert [item.id for item in repository.list()] == [other.id]
