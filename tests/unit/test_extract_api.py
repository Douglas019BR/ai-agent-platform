import json

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from ai_agent_platform.errors import ProviderRateLimitError
from ai_agent_platform.main import create_app, get_provider
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import StructuredGenerationProvider

_FIELDS = {"nome": "string", "idade": "int", "profissao": "string"}
_DYNAMIC = {"nome": "João", "idade": 32, "profissao": "TI"}
_REQUEST = {"text": "João tem 32 anos e trabalha com TI", "fields": _FIELDS}


class FailingProvider(StructuredGenerationProvider):
    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_extract_fields_returns_flat_dynamic_contract() -> None:
    app = create_app(FakeLLMProvider(structured=json.dumps(_DYNAMIC)))
    with TestClient(app) as client:
        response = client.post("/extract", json=_REQUEST)
    assert response.status_code == 200
    assert response.json() == _DYNAMIC


def test_null_fields_returns_200() -> None:
    output = '{"nome": "João", "idade": null, "profissao": null}'
    app = create_app(FakeLLMProvider(structured=output))
    with TestClient(app) as client:
        response = client.post("/extract", json=_REQUEST)
    assert response.status_code == 200
    assert response.json() == {"nome": "João", "idade": None, "profissao": None}


def test_null_date_returns_200() -> None:
    app = create_app(FakeLLMProvider(structured='{"nascimento": null}'))
    with TestClient(app) as client:
        response = client.post(
            "/extract",
            json={"text": "oi", "fields": {"nascimento": "date"}},
        )
    assert response.status_code == 200
    assert response.json() == {"nascimento": None}


@pytest.mark.parametrize(
    "payload",
    [
        {"text": "", "fields": _FIELDS},
        {"text": " ", "fields": _FIELDS},
        {"text": "x" * 4001, "fields": _FIELDS},
        {"text": "oi"},
        {"text": "oi", "fields": {}},
        {"text": "oi", "fields": {"nome": "uuid"}},
        {"text": "oi", "fields": {"_nome": "string"}},
        {"text": "oi", "fields": {"model_config": "string"}},
        {
            "text": "oi",
            "fields": {"a": "string", "b": "string", "c": "string", "d": "string"},
        },
    ],
)
def test_invalid_request_returns_422(payload: dict[str, object]) -> None:
    app = create_app(FakeLLMProvider())
    with TestClient(app) as client:
        response = client.post("/extract", json=payload)
    assert response.status_code == 422


def test_validation_error_does_not_echo_submitted_text() -> None:
    marker = "SEGREDO_VALIDATION"
    app = create_app(FakeLLMProvider())
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "x" * 4000 + marker, "fields": _FIELDS}
        )
    assert response.status_code == 422
    assert marker not in response.text
    assert "input" not in response.text
    assert response.json()["detail"][0]["loc"] == ["text"]


def test_validation_error_does_not_echo_field_keys() -> None:
    marker = "SEGREDO_KEY"
    app = create_app(FakeLLMProvider())
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "oi", "fields": {marker: "uuid"}}
        )
    assert response.status_code == 422
    assert marker not in response.text
    assert response.json()["detail"][0]["loc"] == ["fields"]


@pytest.mark.parametrize(
    "output",
    [
        "não é json",
        json.dumps({"nome": "João", "idade": 32}),
        json.dumps({"nome": "João", "idade": "trinta", "profissao": "TI"}),
    ],
)
def test_invalid_output_is_controlled(output: str) -> None:
    app = create_app(FakeLLMProvider(structured=output))
    with TestClient(app) as client:
        response = client.post("/extract", json=_REQUEST)

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "type": "contract_error",
            "message": "A saída do provedor não atende ao contrato esperado.",
        }
    }
    assert "SEGREDO" not in response.text
    assert "GOOGLE_API_KEY" not in response.text


def test_extra_key_from_model_is_ignored() -> None:
    output = json.dumps({**_DYNAMIC, "extra": "x"})
    app = create_app(FakeLLMProvider(structured=output))
    with TestClient(app) as client:
        response = client.post("/extract", json=_REQUEST)
    assert response.status_code == 200
    assert response.json() == _DYNAMIC


def test_iso_date_returns_200() -> None:
    app = create_app(
        FakeLLMProvider(structured='{"nome": "João", "nascimento": "2026-12-10"}')
    )
    with TestClient(app) as client:
        response = client.post(
            "/extract",
            json={"text": "oi", "fields": {"nome": "string", "nascimento": "date"}},
        )
    assert response.status_code == 200
    assert response.json() == {"nome": "João", "nascimento": "2026-12-10"}


def test_non_iso_date_is_controlled() -> None:
    app = create_app(FakeLLMProvider(structured='{"nome": "João", "nascimento": 0}'))
    with TestClient(app) as client:
        response = client.post(
            "/extract",
            json={"text": "oi", "fields": {"nome": "string", "nascimento": "date"}},
        )
    assert response.status_code == 502
    assert response.json()["error"]["type"] == "contract_error"


def test_non_finite_float_is_controlled() -> None:
    app = create_app(FakeLLMProvider(structured='{"media": Infinity}'))
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "oi", "fields": {"media": "float"}}
        )
    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "type": "contract_error",
            "message": "A saída do provedor não atende ao contrato esperado.",
        }
    }
    assert "GOOGLE_API_KEY" not in response.text


def test_finite_float_returns_200() -> None:
    app = create_app(FakeLLMProvider(structured='{"media": 2.5}'))
    with TestClient(app) as client:
        response = client.post(
            "/extract", json={"text": "oi", "fields": {"media": "float"}}
        )
    assert response.status_code == 200
    assert response.json() == {"media": 2.5}


def test_provider_failure_is_controlled() -> None:
    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_provider] = lambda: FailingProvider()
    with TestClient(app) as client:
        response = client.post("/extract", json=_REQUEST)
    assert response.status_code == 429
    assert response.json()["error"]["type"] == "rate_limit"
    assert "SEGREDO" not in response.text
    assert "GOOGLE_API_KEY" not in response.text
