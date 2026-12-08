from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_agent_platform.errors import (
    ProviderAuthenticationError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from ai_agent_platform.main import create_app, get_provider
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import TextGenerationProvider


class FailingProvider(TextGenerationProvider):
    def __init__(self, error: ProviderError) -> None:
        self._error = error

    def generate(self, prompt: str) -> str:
        raise self._error


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app(FakeLLMProvider("resposta fake determinística"))
    with TestClient(app) as test_client:
        yield test_client


def test_valid_message_returns_contract(client: TestClient) -> None:
    response = client.post("/chat", json={"message": "Explique RAG"})
    assert response.status_code == 200
    assert response.json() == {"response": "resposta fake determinística"}


@pytest.mark.parametrize("message", ["", " ", "\t", "\n"])
def test_empty_message_returns_422(client: TestClient, message: str) -> None:
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 422


def test_oversized_message_returns_422(client: TestClient) -> None:
    response = client.post("/chat", json={"message": "x" * 4001})
    assert response.status_code == 422


def test_validation_error_does_not_echo_submitted_text(client: TestClient) -> None:
    marker = "SEGREDO_VALIDATION"
    response = client.post("/chat", json={"message": "x" * 4000 + marker})
    assert response.status_code == 422
    assert marker not in response.text
    assert "input" not in response.text
    assert response.json()["detail"][0]["loc"] == ["message"]


@pytest.mark.parametrize(
    ("error", "status_code", "error_type"),
    [
        (
            ProviderRateLimitError("Limite de requisições do provedor excedido."),
            429,
            "rate_limit",
        ),
        (
            ProviderAuthenticationError("Falha de autenticação com o provedor de LLM."),
            502,
            "authentication",
        ),
        (
            ProviderUnavailableError("Provedor de LLM indisponível no momento."),
            503,
            "unavailable",
        ),
        (
            ProviderError("O provedor de LLM rejeitou a requisição."),
            502,
            "provider_error",
        ),
        (
            ProviderTimeoutError(
                "O provedor de LLM excedeu o tempo limite da requisição."
            ),
            504,
            "timeout",
        ),
    ],
)
def test_provider_failure_is_controlled(
    client: TestClient, error: ProviderError, status_code: int, error_type: str
) -> None:
    app: FastAPI = create_app(FakeLLMProvider())
    app.dependency_overrides[get_provider] = lambda: FailingProvider(error)
    with TestClient(app) as failing_client:
        response = failing_client.post("/chat", json={"message": "SEGREDO_DO_PROMPT"})

    assert response.status_code == status_code
    assert response.json()["error"]["type"] == error_type
    assert "SEGREDO_DO_PROMPT" not in response.text
    assert "GOOGLE_API_KEY" not in response.text
