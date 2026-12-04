import json
from typing import Any

from fastapi.testclient import TestClient

from ai_agent_platform.errors import ProviderRateLimitError
from ai_agent_platform.main import create_app, get_provider
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import LLMProvider

_TICKET = {
    "title": "Falha no login",
    "priority": "alta",
    "deadline": "2026-12-10",
    "tags": ["login"],
}
_FIELDS = {"nome": "string", "idade": "int", "profissao": "string"}
_DYNAMIC = {"nome": "João", "idade": 32, "profissao": "TI"}


class FailingProvider(LLMProvider):
    def generate(self, prompt: str) -> str:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def _show(label: str, status_code: int, body: Any) -> None:
    print(f"{label:<22} -> {status_code}  {body}")


def main() -> None:
    print("DEMO OFFLINE — sem rede, sem chave de API")

    with TestClient(
        create_app(FakeLLMProvider("resposta fake determinística"))
    ) as client:
        response = client.post("/chat", json={"message": "Explique RAG"})
        _show("POST /chat", response.status_code, response.json())

    with TestClient(create_app(FakeLLMProvider(json.dumps(_TICKET)))) as client:
        response = client.post("/extract", json={"text": "Falha no login"})
        _show("POST /extract ticket", response.status_code, response.json())

    with TestClient(create_app(FakeLLMProvider(json.dumps(_DYNAMIC)))) as client:
        response = client.post(
            "/extract",
            json={"text": "João tem 32 anos e trabalha com TI", "fields": _FIELDS},
        )
        _show("POST /extract campos", response.status_code, response.json())

    with TestClient(create_app(FakeLLMProvider('{"label": "bug"}'))) as client:
        response = client.post(
            "/classify",
            json={"text": "Meu app não abre", "labels": ["bug", "pergunta"]},
        )
        _show("POST /classify", response.status_code, response.json())

    app = create_app(FakeLLMProvider())
    app.dependency_overrides[get_provider] = lambda: FailingProvider()
    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "teste"})
        _show("Erro 429", response.status_code, response.json())

    with TestClient(
        create_app(FakeLLMProvider('{"label": "fora-da-lista"}'))
    ) as client:
        response = client.post("/classify", json={"text": "teste", "labels": ["bug"]})
        _show("Erro 502", response.status_code, response.json())


if __name__ == "__main__":
    main()
