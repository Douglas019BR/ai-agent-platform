import json

import pytest
from fastapi.testclient import TestClient

from ai_agent_platform.errors import ProviderRateLimitError
from ai_agent_platform.main import create_app, get_provider
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import LLMProvider

_PAYLOAD = {
    "title": "Falha no login",
    "priority": "alta",
    "deadline": "2026-12-10",
    "tags": ["login"],
}
_VALID_JSON = json.dumps(_PAYLOAD)


class FailingProvider(LLMProvider):
    def generate(self, prompt: str) -> str:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_extract_valid_text_returns_typed_contract() -> None:
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "Cliente reporta falha no login"}
        )
    assert response.status_code == 200
    assert response.json() == {"ticket": _PAYLOAD}


@pytest.mark.parametrize("text", ["", " ", "\t", "\n"])
def test_extract_empty_text_returns_422(text: str) -> None:
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post("/extract", json={"text": text})
    assert response.status_code == 422


@pytest.mark.parametrize(
    "output",
    ["não é json", json.dumps({"title": "Falha no login"})],
)
def test_extract_invalid_output_is_controlled(output: str) -> None:
    app = create_app(FakeLLMProvider(output))
    with TestClient(app) as client:
        response = client.post("/extract", json={"text": "SEGREDO_DO_TEXTO"})

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "type": "contract_error",
            "message": "A saída do provedor não atende ao contrato esperado.",
        }
    }
    assert "Falha no login" not in response.text
    assert "SEGREDO_DO_TEXTO" not in response.text
    assert "GOOGLE_API_KEY" not in response.text


def test_extract_provider_failure_is_controlled() -> None:
    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_provider] = lambda: FailingProvider()
    with TestClient(app) as client:
        response = client.post("/extract", json={"text": "SEGREDO_DO_TEXTO"})
    assert response.status_code == 429
    assert response.json()["error"]["type"] == "rate_limit"
    assert "SEGREDO_DO_TEXTO" not in response.text
    assert "GOOGLE_API_KEY" not in response.text
