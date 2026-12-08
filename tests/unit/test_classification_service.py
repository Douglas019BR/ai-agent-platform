import pytest

from ai_agent_platform.errors import ContractError, ProviderRateLimitError
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.services.classification_service import ClassificationService


class RecordingProvider(LLMProvider):
    def __init__(self, response: str) -> None:
        self._response = response
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self._response


class FailingProvider(LLMProvider):
    def generate(self, prompt: str) -> str:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_classify_returns_label() -> None:
    service = ClassificationService(FakeLLMProvider('{"label": "bug"}'))
    assert service.classify("Meu app não abre", ["bug", "pergunta"]) == "bug"


def test_classify_rejects_label_outside_list() -> None:
    service = ClassificationService(FakeLLMProvider('{"label": "spam"}'))
    with pytest.raises(ContractError):
        service.classify("Meu app não abre", ["bug"])


def test_classify_keeps_case_sensitive_decision() -> None:
    service = ClassificationService(FakeLLMProvider('{"label": "Bug"}'))
    with pytest.raises(ContractError):
        service.classify("Meu app não abre", ["bug"])


def test_classify_rejects_invalid_json() -> None:
    service = ClassificationService(FakeLLMProvider("não é json"))
    with pytest.raises(ContractError):
        service.classify("Meu app não abre", ["bug"])


def test_classify_builds_prompt_before_calling_provider() -> None:
    provider = RecordingProvider('{"label": "bug"}')
    ClassificationService(provider).classify("Meu app não abre", ["bug"])
    assert len(provider.prompts) == 1
    assert "Meu app não abre" in provider.prompts[0]
    assert "bug" in provider.prompts[0]


def test_classify_propagates_provider_failure() -> None:
    service = ClassificationService(FailingProvider())
    with pytest.raises(ProviderRateLimitError):
        service.classify("Meu app não abre", ["bug"])
