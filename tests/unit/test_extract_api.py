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
_FIELDS = {"nome": "string", "idade": "int", "profissao": "string"}
_DYNAMIC = {"nome": "João", "idade": 32, "profissao": "TI"}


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
    assert response.json() == _PAYLOAD


def test_extract_fields_returns_flat_dynamic_contract() -> None:
    app = create_app(FakeLLMProvider(json.dumps(_DYNAMIC)))
    with TestClient(app) as client:
        response = client.post(
            "/extract",
            json={
                "text": "João tem 32 anos e trabalha com TI",
                "fields": _FIELDS,
            },
        )
    assert response.status_code == 200
    assert response.json() == _DYNAMIC


@pytest.mark.parametrize("text", ["", " ", "\t", "\n"])
def test_extract_empty_text_returns_422(text: str) -> None:
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post("/extract", json={"text": text})
    assert response.status_code == 422


def test_extract_oversized_text_returns_422() -> None:
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post("/extract", json={"text": "x" * 4001})
    assert response.status_code == 422


def test_extract_validation_error_does_not_echo_submitted_text() -> None:
    marker = "SEGREDO_VALIDATION"
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post("/extract", json={"text": "x" * 4000 + marker})
    assert response.status_code == 422
    assert marker not in response.text
    assert "input" not in response.text
    assert response.json()["detail"][0]["loc"] == ["text"]


def test_extract_validation_error_does_not_echo_field_keys() -> None:
    marker = "SEGREDO_KEY"
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "oi", "fields": {marker: "uuid"}}
        )
    assert response.status_code == 422
    assert marker not in response.text
    assert response.json()["detail"][0]["loc"] == ["fields"]


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"nome": "uuid"},
        {"1idade": "string"},
        {"class": "string"},
        {"model_dump": "string"},
        {"model_validate": "string"},
        {"model_config": "string"},
        {"_nome": "string"},
        {"__privado": "string"},
        {"a": "string", "b": "string", "c": "string", "d": "string"},
        {"x" * 65: "string"},
    ],
)
def test_invalid_fields_return_422(fields: dict[str, str]) -> None:
    app = create_app(FakeLLMProvider(_VALID_JSON))
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "João tem 32 anos", "fields": fields}
        )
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


@pytest.mark.parametrize(
    "output",
    [
        json.dumps({**_DYNAMIC, "extra": "x"}),
        json.dumps({"nome": "João", "idade": 32}),
    ],
)
def test_dynamic_invalid_output_is_controlled(output: str) -> None:
    app = create_app(FakeLLMProvider(output))
    with TestClient(app) as client:
        response = client.post(
            "/extract",
            json={"text": "SEGREDO_DO_TEXTO", "fields": _FIELDS},
        )

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "type": "contract_error",
            "message": "A saída do provedor não atende ao contrato esperado.",
        }
    }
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
