from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from google.api_core import exceptions as api_exc
from google.cloud import firestore

from ai_agent_platform.domain.errors import (
    DuplicatePromptNameError,
    PromptNotFoundError,
)
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.errors import (
    PromptRepositoryError,
    RepositoryPermissionError,
    RepositoryTimeoutError,
    RepositoryUnavailableError,
)
from ai_agent_platform.repositories.firestore_prompt_repository import (
    FirestorePromptRepository,
    translate_repository_error,
)

_FIXED_NOW = datetime(2026, 12, 7, tzinfo=UTC)


def _sdk_error(error_cls: type[Exception], message: str) -> Exception:
    factory: Any = error_cls
    return cast(Exception, factory(message))


@pytest.mark.parametrize(
    ("error_cls", "expected"),
    [
        (api_exc.ServiceUnavailable, RepositoryUnavailableError),
        (api_exc.Aborted, RepositoryUnavailableError),
        (api_exc.DeadlineExceeded, RepositoryTimeoutError),
        (api_exc.PermissionDenied, RepositoryPermissionError),
        (api_exc.InternalServerError, PromptRepositoryError),
    ],
)
def test_translate_repository_error(
    error_cls: type[Exception], expected: type[Exception]
) -> None:
    translated = translate_repository_error(_sdk_error(error_cls, "detalhe_do_sdk"))
    assert isinstance(translated, expected)
    assert "detalhe_do_sdk" not in str(translated)


class FakeSnapshot:
    def __init__(self, doc_id: str, data: dict[str, Any] | None) -> None:
        self.id = doc_id
        self._data = data

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return self._data

    def get(self, field: str) -> Any:
        return (self._data or {}).get(field)


class FakeDocument:
    def __init__(self, store: dict[str, dict[str, Any]], doc_id: str) -> None:
        self._store = store
        self._doc_id = doc_id

    def set(self, data: dict[str, Any]) -> None:
        self._store[self._doc_id] = dict(data)

    def get(self) -> FakeSnapshot:
        return FakeSnapshot(self._doc_id, self._store.get(self._doc_id))

    def update(self, data: dict[str, Any]) -> None:
        self._store[self._doc_id].update(data)

    def delete(self) -> None:
        self._store.pop(self._doc_id, None)


class FakeQuery:
    def __init__(
        self, store: dict[str, dict[str, Any]], field: str, value: Any
    ) -> None:
        self._store = store
        self._field = field
        self._value = value

    def stream(self) -> Iterator[FakeSnapshot]:
        return iter(
            FakeSnapshot(doc_id, data)
            for doc_id, data in self._store.items()
            if data.get(self._field) == self._value
        )


class FakeCollection:
    def __init__(self, store: dict[str, dict[str, Any]]) -> None:
        self._store = store

    def document(self, doc_id: str) -> FakeDocument:
        return FakeDocument(self._store, doc_id)

    def where(self, filter: Any) -> FakeQuery:
        return FakeQuery(self._store, filter.field_path, filter.value)


class FakeTransaction:
    def get_all(self, doc_refs: list[FakeDocument]) -> list[FakeSnapshot]:
        return [doc_ref.get() for doc_ref in doc_refs]

    def set(self, doc_ref: FakeDocument, data: dict[str, Any]) -> None:
        doc_ref.set(data)

    def update(self, doc_ref: FakeDocument, data: dict[str, Any]) -> None:
        doc_ref.update(data)

    def delete(self, doc_ref: FakeDocument) -> None:
        doc_ref.delete()


class FakeClient:
    def __init__(self) -> None:
        self._stores: dict[str, dict[str, dict[str, Any]]] = {}

    def collection(self, name: str) -> FakeCollection:
        return FakeCollection(self._stores.setdefault(name, {}))

    def transaction(self) -> FakeTransaction:
        return FakeTransaction()


def _fake_runner(client: Any, body: Any, value: Any) -> None:
    body(FakeTransaction(), value)


def _repository() -> FirestorePromptRepository:
    return FirestorePromptRepository(
        cast(firestore.Client, FakeClient()),
        clock=lambda: _FIXED_NOW,
        transaction_runner=_fake_runner,
    )


def test_save_and_get_round_trip() -> None:
    repository = _repository()
    prompt = Prompt(id=uuid4(), name="resumo", content="conteúdo sintético")
    repository.save(prompt)
    assert repository.get(prompt.id) == prompt


def test_get_missing_raises() -> None:
    with pytest.raises(PromptNotFoundError):
        _repository().get(uuid4())


def test_list_excludes_deleted() -> None:
    repository = _repository()
    prompt = Prompt(id=uuid4(), name="resumo", content="a")
    repository.save(prompt)
    assert [item.id for item in repository.list()] == [prompt.id]
    repository.delete(prompt.id)
    assert repository.list() == []


def test_delete_is_soft_and_repeated_delete_raises() -> None:
    repository = _repository()
    prompt = Prompt(id=uuid4(), name="resumo", content="a")
    repository.save(prompt)
    repository.delete(prompt.id)
    assert repository.get(prompt.id).deleted_at == _FIXED_NOW
    with pytest.raises(PromptNotFoundError):
        repository.delete(prompt.id)


def test_save_resurrects_deleted() -> None:
    repository = _repository()
    prompt = Prompt(id=uuid4(), name="resumo", content="a")
    repository.save(prompt)
    repository.delete(prompt.id)
    repository.save(prompt.model_copy(update={"deleted_at": _FIXED_NOW}))
    assert repository.get(prompt.id).deleted_at is None
    assert [item.id for item in repository.list()] == [prompt.id]


def test_save_rejects_duplicate_active_name() -> None:
    repository = _repository()
    repository.save(Prompt(id=uuid4(), name="resumo", content="a"))
    with pytest.raises(DuplicatePromptNameError):
        repository.save(Prompt(id=uuid4(), name="resumo", content="b"))


def test_update_requires_active_and_unique_name() -> None:
    repository = _repository()
    first = Prompt(id=uuid4(), name="resumo", content="a")
    second = Prompt(id=uuid4(), name="outro", content="b")
    repository.save(first)
    repository.save(second)

    repository.update(first.model_copy(update={"name": "novo", "content": "c"}))
    assert repository.get(first.id).name == "novo"

    with pytest.raises(DuplicatePromptNameError):
        repository.update(second.model_copy(update={"name": "novo"}))

    with pytest.raises(PromptNotFoundError):
        repository.update(Prompt(id=uuid4(), name="livre", content="x"))

    repository.delete(first.id)
    with pytest.raises(PromptNotFoundError):
        repository.update(first.model_copy(update={"name": "outro2"}))


def test_infra_error_is_translated() -> None:
    class BrokenTransaction:
        def get_all(self, doc_refs: list[FakeDocument]) -> list[FakeSnapshot]:
            raise _sdk_error(api_exc.ServiceUnavailable, "detalhe_do_sdk")

    class BrokenClient:
        def collection(self, name: str) -> FakeCollection:
            return FakeCollection({})

        def transaction(self) -> BrokenTransaction:
            return BrokenTransaction()

    def broken_runner(client: Any, body: Any, value: Any) -> None:
        body(BrokenTransaction(), value)

    repository = FirestorePromptRepository(
        cast(firestore.Client, BrokenClient()),
        clock=lambda: _FIXED_NOW,
        transaction_runner=broken_runner,
    )
    prompt = Prompt(id=UUID(int=1), name="a", content="b")
    with pytest.raises(RepositoryUnavailableError) as exc_info:
        repository.save(prompt)
    assert "detalhe_do_sdk" not in str(exc_info.value)
