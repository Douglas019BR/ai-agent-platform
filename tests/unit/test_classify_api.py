import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from ai_agent_platform.errors import ProviderRateLimitError
from ai_agent_platform.main import create_app, get_provider
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import StructuredGenerationProvider


class FailingProvider(StructuredGenerationProvider):
    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_classify_valid_returns_label() -> None:
    app = create_app(FakeLLMProvider(structured='{"label": "bug"}'))
    with TestClient(app) as client:
        response = client.post(
            "/classify",
            json={"text": "Meu app não abre", "labels": ["bug", "pergunta"]},
        )
    assert response.status_code == 200
    assert response.json() == {"label": "bug"}


@pytest.mark.parametrize(
    "payload",
    [
        {"text": "", "labels": ["bug"]},
        {"text": " ", "labels": ["bug"]},
        {"text": "\t", "labels": ["bug"]},
        {"text": "oi", "labels": []},
        {"text": "oi", "labels": [""]},
        {"text": "oi", "labels": [" "]},
        {"text": "oi", "labels": ["\n"]},
        {"text": "x" * 4001, "labels": ["bug"]},
        {"text": "oi", "labels": ["bug"] * 11},
        {"text": "oi", "labels": ["x" * 65]},
    ],
)
def test_invalid_request_returns_422(payload: dict[str, object]) -> None:
    app = create_app(FakeLLMProvider())
    with TestClient(app) as client:
        response = client.post("/classify", json=payload)
    assert response.status_code == 422


def test_classify_validation_error_does_not_echo_labels() -> None:
    marker = "SEGREDO_LABEL"
    app = create_app(FakeLLMProvider())
    with TestClient(app) as client:
        response = client.post(
            "/classify", json={"text": "oi", "labels": ["x" * 63 + marker]}
        )
    assert response.status_code == 422
    assert marker not in response.text
    assert "input" not in response.text
    assert response.json()["detail"][0]["loc"] == ["labels"]


def test_label_outside_list_is_controlled() -> None:
    app = create_app(FakeLLMProvider(structured='{"label": "fora-da-lista"}'))
    with TestClient(app) as client:
        response = client.post(
            "/classify",
            json={"text": "SEGREDO_DO_TEXTO", "labels": ["bug"]},
        )
    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "type": "contract_error",
            "message": "O rótulo retornado não está na lista permitida.",
        }
    }
    assert "fora-da-lista" not in response.text
    assert "SEGREDO_DO_TEXTO" not in response.text
    assert "GOOGLE_API_KEY" not in response.text


def test_label_case_mismatch_is_controlled() -> None:
    app = create_app(FakeLLMProvider(structured='{"label": "Bug"}'))
    with TestClient(app) as client:
        response = client.post(
            "/classify",
            json={"text": "Meu app não abre", "labels": ["bug"]},
        )
    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "type": "contract_error",
            "message": "O rótulo retornado não está na lista permitida.",
        }
    }
    assert "Bug" not in response.text


def test_provider_failure_is_controlled() -> None:
    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_provider] = lambda: FailingProvider()
    with TestClient(app) as client:
        response = client.post(
            "/classify",
            json={"text": "SEGREDO_DO_TEXTO", "labels": ["bug"]},
        )
    assert response.status_code == 429
    assert response.json()["error"]["type"] == "rate_limit"
    assert "SEGREDO_DO_TEXTO" not in response.text
    assert "GOOGLE_API_KEY" not in response.text
