from collections.abc import Callable
from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

import pytest

from ai_agent_platform.domain.errors import (
    DuplicatePromptNameError,
    PromptNotFoundError,
)
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.firestore_emulator import (
    DEFAULT_EMULATOR_PROJECT,
    build_emulator_client,
    clear_firestore,
    require_emulator_host,
)
from ai_agent_platform.repositories.firestore_prompt_repository import (
    FirestorePromptRepository,
)
from ai_agent_platform.repositories.memory_prompt_repository import (
    InMemoryPromptRepository,
)

_FIXED_NOW = datetime(2026, 12, 7, tzinfo=UTC)


def _memory_factory() -> PromptRepository:
    return InMemoryPromptRepository(clock=lambda: _FIXED_NOW)


def _firestore_factory() -> PromptRepository:
    host = require_emulator_host()
    clear_firestore(DEFAULT_EMULATOR_PROJECT, host)
    client = build_emulator_client(DEFAULT_EMULATOR_PROJECT)
    return FirestorePromptRepository(client, clock=lambda: _FIXED_NOW)


@pytest.fixture(
    params=[
        pytest.param(_memory_factory, id="in-memory"),
        pytest.param(_firestore_factory, id="firestore", marks=pytest.mark.integration),
    ]
)
def make_repository(request: pytest.FixtureRequest) -> Callable[[], PromptRepository]:
    return cast(Callable[[], PromptRepository], request.param)


def _prompt(name: str = "exemplo") -> Prompt:
    return Prompt(id=uuid4(), name=name, content="conteúdo sintético")


def test_save_then_get(make_repository: Callable[[], PromptRepository]) -> None:
    repository = make_repository()
    prompt = _prompt()
    repository.save(prompt)
    assert repository.get(prompt.id) == prompt


def test_get_missing(make_repository: Callable[[], PromptRepository]) -> None:
    repository = make_repository()
    missing = uuid4()
    with pytest.raises(PromptNotFoundError) as exc_info:
        repository.get(missing)
    assert exc_info.value.prompt_id == missing


def test_list_empty(make_repository: Callable[[], PromptRepository]) -> None:
    assert make_repository().list() == []


def test_list_returns_all_saved_ids(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompts = [_prompt("a"), _prompt("b")]
    for prompt in prompts:
        repository.save(prompt)
    assert {item.id for item in repository.list()} == {item.id for item in prompts}


def test_save_upserts(make_repository: Callable[[], PromptRepository]) -> None:
    repository = make_repository()
    prompt = _prompt()
    repository.save(prompt)
    repository.save(prompt.model_copy(update={"name": "novo nome"}))
    assert repository.get(prompt.id).name == "novo nome"
    assert len(repository.list()) == 1


def test_delete_is_soft(make_repository: Callable[[], PromptRepository]) -> None:
    repository = make_repository()
    prompt = _prompt()
    repository.save(prompt)
    repository.delete(prompt.id)
    deleted = repository.get(prompt.id)
    assert deleted.deleted_at == _FIXED_NOW
    assert prompt.deleted_at is None
    assert repository.list() == []


def test_delete_missing(make_repository: Callable[[], PromptRepository]) -> None:
    repository = make_repository()
    missing = uuid4()
    with pytest.raises(PromptNotFoundError):
        repository.delete(missing)


def test_delete_twice_raises(make_repository: Callable[[], PromptRepository]) -> None:
    repository = make_repository()
    prompt = _prompt()
    repository.save(prompt)
    repository.delete(prompt.id)
    first_deleted_at = repository.get(prompt.id).deleted_at
    with pytest.raises(PromptNotFoundError):
        repository.delete(prompt.id)
    assert repository.get(prompt.id).deleted_at == first_deleted_at


def test_save_resurrects_deleted(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompt = _prompt()
    repository.save(prompt)
    repository.delete(prompt.id)
    repository.save(prompt.model_copy(update={"deleted_at": _FIXED_NOW}))
    assert repository.get(prompt.id).deleted_at is None
    assert [item.id for item in repository.list()] == [prompt.id]


def test_save_rejects_duplicate_active_name(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    repository.save(_prompt("resumo"))
    other = _prompt("resumo")
    with pytest.raises(DuplicatePromptNameError):
        repository.save(other)
    with pytest.raises(PromptNotFoundError):
        repository.get(other.id)


def test_name_reusable_after_delete(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    first = _prompt("resumo")
    repository.save(first)
    repository.delete(first.id)
    second = _prompt("resumo")
    repository.save(second)
    assert [item.id for item in repository.list()] == [second.id]


def test_rename_releases_old_name(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompt = _prompt("antigo")
    repository.save(prompt)
    repository.save(prompt.model_copy(update={"name": "novo"}))
    other = _prompt("antigo")
    repository.save(other)
    assert {item.id for item in repository.list()} == {prompt.id, other.id}


def test_resurrect_rejects_if_name_taken(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    original = _prompt("resumo")
    repository.save(original)
    repository.save(_prompt("outro"))
    repository.delete(original.id)
    repository.save(_prompt("resumo"))
    with pytest.raises(DuplicatePromptNameError):
        repository.save(original.model_copy(update={"deleted_at": _FIXED_NOW}))


def test_resurrection_does_not_delete_another_active_prompt_guard(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    first = _prompt("x")
    repository.save(first)
    repository.delete(first.id)
    second = _prompt("x")
    repository.save(second)
    repository.save(first.model_copy(update={"name": "y", "deleted_at": _FIXED_NOW}))
    with pytest.raises(DuplicatePromptNameError):
        repository.save(_prompt("x"))


def test_update_changes_name_and_content(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompt = _prompt("antigo")
    repository.save(prompt)
    repository.update(prompt.model_copy(update={"name": "novo", "content": "b"}))
    stored = repository.get(prompt.id)
    assert stored.name == "novo"
    assert stored.content == "b"
    assert stored.deleted_at is None


def test_update_rename_releases_old_name(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompt = _prompt("antigo")
    repository.save(prompt)
    repository.update(prompt.model_copy(update={"name": "novo"}))
    other = _prompt("antigo")
    repository.save(other)
    assert {item.id for item in repository.list()} == {prompt.id, other.id}


def test_update_missing_raises(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    missing = _prompt()
    with pytest.raises(PromptNotFoundError):
        repository.update(missing)


def test_update_deleted_raises(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompt = _prompt()
    repository.save(prompt)
    repository.delete(prompt.id)
    with pytest.raises(PromptNotFoundError):
        repository.update(prompt.model_copy(update={"name": "novo"}))


def test_update_duplicate_name_raises(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    first = _prompt("resumo")
    second = _prompt("outro")
    repository.save(first)
    repository.save(second)
    with pytest.raises(DuplicatePromptNameError):
        repository.update(second.model_copy(update={"name": "resumo"}))


def test_update_same_name_only_content(
    make_repository: Callable[[], PromptRepository],
) -> None:
    repository = make_repository()
    prompt = _prompt("resumo")
    repository.save(prompt)
    repository.update(prompt.model_copy(update={"content": "novo conteúdo"}))
    assert repository.get(prompt.id).content == "novo conteúdo"
    assert len(repository.list()) == 1
