from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from google.api_core import exceptions as api_exc
from google.cloud import firestore

from ai_agent_platform.domain.errors import PromptNotFoundError
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.errors import (
    PromptRepositoryError,
    RepositoryPermissionError,
    RepositoryTimeoutError,
    RepositoryUnavailableError,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def translate_repository_error(exc: Exception) -> PromptRepositoryError:
    if isinstance(exc, api_exc.ServiceUnavailable):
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
    ) -> None:
        self._collection = client.collection("prompts")
        self._clock = clock

    @staticmethod
    def _to_prompt(prompt_id: UUID, data: dict[str, Any]) -> Prompt:
        return Prompt(
            id=prompt_id,
            name=data["name"],
            content=data["content"],
            deleted_at=data.get("deleted_at"),
        )

    def save(self, prompt: Prompt) -> None:
        try:
            self._collection.document(str(prompt.id)).set(
                {
                    "name": prompt.name,
                    "content": prompt.content,
                    "deleted_at": None,
                }
            )
        except Exception as exc:
            raise translate_repository_error(exc) from exc

    def get(self, prompt_id: UUID) -> Prompt:
        try:
            snapshot = self._collection.document(str(prompt_id)).get()
        except Exception as exc:
            raise translate_repository_error(exc) from exc
        if not snapshot.exists:
            raise PromptNotFoundError(prompt_id)
        return self._to_prompt(prompt_id, snapshot.to_dict() or {})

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

    def delete(self, prompt_id: UUID) -> None:
        try:
            ref = self._collection.document(str(prompt_id))
            snapshot = ref.get()
            if not snapshot.exists:
                raise PromptNotFoundError(prompt_id)
            if (snapshot.to_dict() or {}).get("deleted_at") is not None:
                raise PromptNotFoundError(prompt_id)
            ref.update({"deleted_at": self._clock()})
        except PromptNotFoundError:
            raise
        except Exception as exc:
            raise translate_repository_error(exc) from exc
