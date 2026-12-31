from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.errors import RepositoryUnavailableError
from ai_agent_platform.main import create_app, get_prompt_repository
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider


def _client() -> TestClient:
    return TestClient(create_app(FakeLLMProvider()))


def test_create_prompt_returns_201() -> None:
    with _client() as client:
        response = client.post(
            "/prompts", json={"name": "resumo", "content": "Resuma em 3 linhas."}
        )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "resumo"
    assert body["content"] == "Resuma em 3 linhas."
    assert body["deleted_at"] is None


def test_create_duplicate_returns_409() -> None:
    with _client() as client:
        client.post("/prompts", json={"name": "resumo", "content": "a"})
        response = client.post(
            "/prompts", json={"name": "resumo", "content": "SEGREDO_CONTEUDO"}
        )
    assert response.status_code == 409
    assert response.json()["error"]["type"] == "duplicate_prompt_name"
    assert "SEGREDO_CONTEUDO" not in response.text


def test_create_blank_returns_422_without_echo() -> None:
    with _client() as client:
        response = client.post(
            "/prompts", json={"name": " ", "content": "SEGREDO_CONTEUDO"}
        )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["name"]
    assert "SEGREDO_CONTEUDO" not in response.text


def test_list_prompts() -> None:
    with _client() as client:
        assert client.get("/prompts").json() == []
        created = client.post(
            "/prompts", json={"name": "resumo", "content": "a"}
        ).json()
        assert client.get("/prompts").json() == [created]


def test_get_prompt() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "resumo", "content": "a"}
        ).json()
        response = client.get(f"/prompts/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_returns_404() -> None:
    with _client() as client:
        response = client.get(f"/prompts/{uuid4()}")
    assert response.status_code == 404
    assert response.json()["error"]["type"] == "prompt_not_found"


def test_get_invalid_uuid_returns_422() -> None:
    with _client() as client:
        response = client.get("/prompts/nao-e-uuid")
    assert response.status_code == 422


def test_delete_returns_204_and_get_shows_deleted_at() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "resumo", "content": "a"}
        ).json()
        response = client.delete(f"/prompts/{created['id']}")
        assert response.status_code == 204
        after = client.get(f"/prompts/{created['id']}")
        assert after.status_code == 200
        assert after.json()["deleted_at"] is not None
        assert client.get("/prompts").json() == []


def test_delete_missing_returns_404() -> None:
    with _client() as client:
        response = client.delete(f"/prompts/{uuid4()}")
    assert response.status_code == 404
    assert response.json()["error"]["type"] == "prompt_not_found"


class FailingRepository(PromptRepository):
    def update(self, prompt: Prompt) -> None:
        raise RepositoryUnavailableError(
            "Falha de comunicação com o armazenamento de prompts."
        )

    def save(self, prompt: Prompt) -> None:
        raise RepositoryUnavailableError(
            "Falha de comunicação com o armazenamento de prompts."
        )

    def get(self, prompt_id: object) -> Prompt:
        raise RepositoryUnavailableError(
            "Falha de comunicação com o armazenamento de prompts."
        )

    def list(self) -> list[Prompt]:
        raise RepositoryUnavailableError(
            "Falha de comunicação com o armazenamento de prompts."
        )

    def delete(self, prompt_id: object) -> None:
        raise RepositoryUnavailableError(
            "Falha de comunicação com o armazenamento de prompts."
        )


def test_repository_unavailable_returns_503() -> None:
    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_prompt_repository] = lambda: FailingRepository()
    with TestClient(app) as client:
        response = client.get("/prompts")
    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "type": "repository_unavailable",
            "message": "Falha de comunicação com o armazenamento de prompts.",
        }
    }


def test_delete_twice_returns_404() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "resumo", "content": "a"}
        ).json()
        assert client.delete(f"/prompts/{created['id']}").status_code == 204
        response = client.delete(f"/prompts/{created['id']}")
    assert response.status_code == 404
    assert response.json()["error"]["type"] == "prompt_not_found"


def test_update_prompt_returns_200() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "antigo", "content": "a"}
        ).json()
        response = client.put(
            f"/prompts/{created['id']}", json={"name": "novo", "content": "b"}
        )
    assert response.status_code == 200
    assert response.json() == {
        "id": created["id"],
        "name": "novo",
        "content": "b",
        "deleted_at": None,
    }


def test_update_missing_returns_404() -> None:
    with _client() as client:
        response = client.put(f"/prompts/{uuid4()}", json={"name": "x", "content": "y"})
    assert response.status_code == 404
    assert response.json()["error"]["type"] == "prompt_not_found"


def test_update_deleted_returns_404() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "antigo", "content": "a"}
        ).json()
        client.delete(f"/prompts/{created['id']}")
        response = client.put(
            f"/prompts/{created['id']}", json={"name": "novo", "content": "b"}
        )
    assert response.status_code == 404
    assert response.json()["error"]["type"] == "prompt_not_found"


def test_update_duplicate_name_returns_409() -> None:
    with _client() as client:
        client.post("/prompts", json={"name": "resumo", "content": "a"})
        second = client.post("/prompts", json={"name": "outro", "content": "b"}).json()
        response = client.put(
            f"/prompts/{second['id']}",
            json={"name": "resumo", "content": "SEGREDO_CONTEUDO"},
        )
    assert response.status_code == 409
    assert response.json()["error"]["type"] == "duplicate_prompt_name"
    assert "SEGREDO_CONTEUDO" not in response.text


def test_update_blank_returns_422_without_echo() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "antigo", "content": "a"}
        ).json()
        response = client.put(
            f"/prompts/{created['id']}",
            json={"name": " ", "content": "SEGREDO_CONTEUDO"},
        )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["name"]
    assert "SEGREDO_CONTEUDO" not in response.text


def test_update_slash_in_name_returns_422() -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "antigo", "content": "a"}
        ).json()
        response = client.put(
            f"/prompts/{created['id']}",
            json={"name": "a/b", "content": "SEGREDO_CONTEUDO"},
        )
    assert response.status_code == 422
    assert "SEGREDO_CONTEUDO" not in response.text


@pytest.mark.parametrize("name", ["a/b", ".", "..", "__reservado__", "é" * 751])
def test_create_firestore_invalid_name_returns_422(name: str) -> None:
    with _client() as client:
        response = client.post(
            "/prompts", json={"name": name, "content": "SEGREDO_CONTEUDO"}
        )
    assert response.status_code == 422
    assert "SEGREDO_CONTEUDO" not in response.text


@pytest.mark.parametrize("name", ["a/b", ".", "..", "__reservado__", "é" * 751])
def test_update_firestore_invalid_name_returns_422(name: str) -> None:
    with _client() as client:
        created = client.post(
            "/prompts", json={"name": "antigo", "content": "a"}
        ).json()
        response = client.put(
            f"/prompts/{created['id']}",
            json={"name": name, "content": "SEGREDO_CONTEUDO"},
        )
    assert response.status_code == 422
    assert "SEGREDO_CONTEUDO" not in response.text


def test_corrupt_stored_prompt_returns_repository_error_not_422() -> None:
    class CorruptSnapshot:
        exists = True

        def to_dict(self) -> dict[str, object]:
            return {"name": "x", "content": None}

    class CorruptDocument:
        def get(self) -> CorruptSnapshot:
            return CorruptSnapshot()

    class CorruptCollection:
        def document(self, doc_id: str) -> CorruptDocument:
            return CorruptDocument()

    class CorruptClient:
        def collection(self, name: str) -> CorruptCollection:
            return CorruptCollection()

    from ai_agent_platform.repositories.firestore_prompt_repository import (
        FirestorePromptRepository,
    )

    repository = FirestorePromptRepository(CorruptClient())  # type: ignore[arg-type]
    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_prompt_repository] = lambda: repository
    with TestClient(app, raise_server_exceptions=False) as client_http:
        response = client_http.get(f"/prompts/{uuid4()}")
    assert response.status_code == 502
    assert response.json()["error"]["type"] == "repository_error"


def test_update_invalid_uuid_returns_422() -> None:
    with _client() as client:
        response = client.put("/prompts/nao-e-uuid", json={"name": "x", "content": "y"})
    assert response.status_code == 422


def test_update_repository_unavailable_returns_503() -> None:
    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_prompt_repository] = lambda: FailingRepository()
    with TestClient(app) as client:
        response = client.put(f"/prompts/{uuid4()}", json={"name": "x", "content": "y"})
    assert response.status_code == 503
    assert response.json()["error"]["type"] == "repository_unavailable"
