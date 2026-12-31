from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from google.api_core import exceptions as api_exc
from google.cloud import firestore

from ai_agent_platform.domain.errors import (
    DuplicatePromptNameError,
    PromptNotFoundError,
)
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.errors import (
    PromptRepositoryError,
    RepositoryPermissionError,
    RepositoryTimeoutError,
    RepositoryUnavailableError,
)

COLLECTION = "prompts"
GUARD_COLLECTION = "prompt_names"

TransactionBody = Callable[..., None]
TransactionRunner = Callable[[firestore.Client, TransactionBody, Any], None]


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _default_transaction_runner(
    client: firestore.Client, body: TransactionBody, value: Any
) -> None:
    @firestore.transactional
    def run(transaction: Any, arg: Any) -> None:
        body(transaction, arg)

    run(client.transaction(), value)


def translate_repository_error(exc: Exception) -> PromptRepositoryError:
    if isinstance(exc, (api_exc.ServiceUnavailable, api_exc.Aborted)) or (
        isinstance(exc, ValueError) and isinstance(exc.__cause__, api_exc.Aborted)
    ):
        return RepositoryUnavailableError(
            "Falha de comunicação com o armazenamento de prompts."
        )
    if isinstance(exc, api_exc.DeadlineExceeded):
        return RepositoryTimeoutError(
            "Tempo limite excedido no armazenamento de prompts."
        )
    if isinstance(exc, api_exc.PermissionDenied):
        return RepositoryPermissionError(
            "Permissão negada no armazenamento de prompts."
        )
    return PromptRepositoryError("Falha de comunicação com o armazenamento de prompts.")


class FirestorePromptRepository(PromptRepository):
    def __init__(
        self,
        client: firestore.Client,
        clock: Callable[[], datetime] = _utc_now,
        transaction_runner: TransactionRunner = _default_transaction_runner,
    ) -> None:
        self._client = client
        self._collection = client.collection(COLLECTION)
        self._guards = client.collection(GUARD_COLLECTION)
        self._clock = clock
        self._run_transaction: Callable[[TransactionBody, Any], None] = (
            lambda body, value: transaction_runner(client, body, value)
        )

    @staticmethod
    def _to_prompt(prompt_id: UUID, data: dict[str, Any]) -> Prompt:
        return Prompt(
            id=prompt_id,
            name=data["name"],
            content=data["content"],
            deleted_at=data.get("deleted_at"),
        )

    def _write_body(
        self, transaction: Any, prompt: Prompt, *, require_active: bool
    ) -> None:
        guard_ref = self._guards.document(prompt.name)
        prompt_ref = self._collection.document(str(prompt.id))

        snapshots = transaction.get_all([guard_ref, prompt_ref])
        by_path = {snapshot.reference.path: snapshot for snapshot in snapshots}
        guard = by_path[guard_ref.path]
        current = by_path[prompt_ref.path]
        if require_active and (
            not current.exists or current.get("deleted_at") is not None
        ):
            raise PromptNotFoundError(prompt.id)
        if guard.exists and guard.get("prompt_id") != str(prompt.id):
            raise DuplicatePromptNameError(prompt.name)

        old_name = current.get("name") if current.exists else None
        old_guard_ref = (
            self._guards.document(old_name)
            if old_name and old_name != prompt.name
            else None
        )
        old_guard = (
            next(transaction.get_all([old_guard_ref]))
            if old_guard_ref is not None
            else None
        )

        transaction.set(
            prompt_ref,
            {
                "name": prompt.name,
                "content": prompt.content,
                "deleted_at": None,
            },
        )
        transaction.set(guard_ref, {"prompt_id": str(prompt.id)})

        if (
            old_guard_ref is not None
            and old_guard is not None
            and old_guard.exists
            and old_guard.get("prompt_id") == str(prompt.id)
        ):
            transaction.delete(old_guard_ref)

    def _save_body(self, transaction: Any, prompt: Prompt) -> None:
        self._write_body(transaction, prompt, require_active=False)

    def _update_body(self, transaction: Any, prompt: Prompt) -> None:
        self._write_body(transaction, prompt, require_active=True)

    def _run_write(self, body: TransactionBody, prompt: Prompt) -> None:
        try:
            self._run_transaction(body, prompt)
        except (DuplicatePromptNameError, PromptNotFoundError, PromptRepositoryError):
            raise
        except Exception as exc:
            raise translate_repository_error(exc) from exc

    def save(self, prompt: Prompt) -> None:
        self._run_write(self._save_body, prompt)

    def update(self, prompt: Prompt) -> None:
        self._run_write(self._update_body, prompt)

    def get(self, prompt_id: UUID) -> Prompt:
        try:
            snapshot = self._collection.document(str(prompt_id)).get()
            if not snapshot.exists:
                raise PromptNotFoundError(prompt_id)
            return self._to_prompt(prompt_id, snapshot.to_dict() or {})
        except PromptNotFoundError:
            raise
        except Exception as exc:
            raise translate_repository_error(exc) from exc

    def list(self) -> list[Prompt]:
        try:
            snapshots = self._collection.where(
                filter=firestore.FieldFilter("deleted_at", "==", None)
            ).stream()
            return [
                self._to_prompt(UUID(snapshot.id), snapshot.to_dict() or {})
                for snapshot in snapshots
            ]
        except Exception as exc:
            raise translate_repository_error(exc) from exc

    def _delete_body(self, transaction: Any, prompt_id: UUID) -> None:
        prompt_ref = self._collection.document(str(prompt_id))
        (snapshot,) = transaction.get_all([prompt_ref])
        if not snapshot.exists or snapshot.get("deleted_at") is not None:
            raise PromptNotFoundError(prompt_id)
        name = snapshot.get("name")
        transaction.update(prompt_ref, {"deleted_at": self._clock()})
        transaction.delete(self._guards.document(name))

    def delete(self, prompt_id: UUID) -> None:
        try:
            self._run_transaction(self._delete_body, prompt_id)
        except (PromptNotFoundError, PromptRepositoryError):
            raise
        except Exception as exc:
            raise translate_repository_error(exc) from exc
