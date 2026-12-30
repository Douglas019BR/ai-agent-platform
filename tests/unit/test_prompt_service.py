from datetime import UTC, datetime
from uuid import uuid4

import pytest

from ai_agent_platform.domain.errors import (
    DuplicatePromptNameError,
    PromptNotFoundError,
)
from ai_agent_platform.repositories.memory_prompt_repository import (
    InMemoryPromptRepository,
)
from ai_agent_platform.services.prompt_service import PromptService

_FIXED_NOW = datetime(2026, 12, 7, tzinfo=UTC)


def _service() -> PromptService:
    return PromptService(InMemoryPromptRepository(clock=lambda: _FIXED_NOW))


def test_create_returns_prompt_with_generated_id() -> None:
    prompt = _service().create("resumo", "conteúdo sintético")
    assert prompt.id is not None
    assert prompt.name == "resumo"
    assert prompt.content == "conteúdo sintético"
    assert prompt.deleted_at is None


def test_create_persists() -> None:
    service = _service()
    prompt = service.create("resumo", "conteúdo sintético")
    assert service.get(prompt.id) == prompt


def test_create_rejects_duplicate_name() -> None:
    service = _service()
    service.create("resumo", "a")
    with pytest.raises(DuplicatePromptNameError) as exc_info:
        service.create("resumo", "b")
    assert exc_info.value.name == "resumo"


def test_create_allows_name_after_delete() -> None:
    service = _service()
    first = service.create("resumo", "a")
    service.delete(first.id)
    assert service.create("resumo", "b").name == "resumo"


def test_get_missing_raises() -> None:
    with pytest.raises(PromptNotFoundError):
        _service().get(uuid4())


def test_get_soft_deleted_returns_prompt() -> None:
    service = _service()
    prompt = service.create("resumo", "a")
    service.delete(prompt.id)
    assert service.get(prompt.id).deleted_at == _FIXED_NOW


def test_list_excludes_deleted() -> None:
    service = _service()
    assert service.list() == []
    prompt = service.create("resumo", "a")
    assert [item.id for item in service.list()] == [prompt.id]
    service.delete(prompt.id)
    assert service.list() == []


def test_delete_missing_raises() -> None:
    with pytest.raises(PromptNotFoundError):
        _service().delete(uuid4())


def test_update_returns_updated_prompt() -> None:
    service = _service()
    prompt = service.create("antigo", "a")
    updated = service.update(prompt.id, "novo", "b")
    assert updated.name == "novo"
    assert updated.content == "b"
    assert service.get(prompt.id) == updated


def test_update_missing_raises() -> None:
    with pytest.raises(PromptNotFoundError):
        _service().update(uuid4(), "x", "y")


def test_update_deleted_raises() -> None:
    service = _service()
    prompt = service.create("antigo", "a")
    service.delete(prompt.id)
    with pytest.raises(PromptNotFoundError):
        service.update(prompt.id, "novo", "b")


def test_update_duplicate_name_raises() -> None:
    service = _service()
    first = service.create("resumo", "a")
    second = service.create("outro", "b")
    with pytest.raises(DuplicatePromptNameError):
        service.update(second.id, first.name, "c")


def test_delete_twice_raises() -> None:
    service = _service()
    prompt = service.create("resumo", "a")
    service.delete(prompt.id)
    with pytest.raises(PromptNotFoundError):
        service.delete(prompt.id)
