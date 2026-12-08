import json

import pytest

from ai_agent_platform.errors import ContractError, ProviderRateLimitError
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.services.extraction_service import ExtractionService

_FIELDS = {"nome": "string", "idade": "int"}


class FailingProvider(LLMProvider):
    def generate(self, prompt: str) -> str:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_extract_returns_validated_model() -> None:
    output = json.dumps({"nome": "João", "idade": 32})
    service = ExtractionService(FakeLLMProvider(output))
    assert service.extract("João tem 32 anos", _FIELDS).model_dump() == {
        "nome": "João",
        "idade": 32,
    }


def test_extract_accepts_null_value() -> None:
    output = json.dumps({"nome": "João", "idade": None})
    service = ExtractionService(FakeLLMProvider(output))
    assert service.extract("João", _FIELDS).model_dump() == {
        "nome": "João",
        "idade": None,
    }


def test_extract_rejects_invalid_contract() -> None:
    service = ExtractionService(FakeLLMProvider('{"nome": "João"}'))
    with pytest.raises(ContractError):
        service.extract("João", _FIELDS)


def test_extract_propagates_provider_failure() -> None:
    service = ExtractionService(FailingProvider())
    with pytest.raises(ProviderRateLimitError):
        service.extract("João", _FIELDS)
