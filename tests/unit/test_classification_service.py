import pytest
from pydantic import BaseModel

from ai_agent_platform.errors import ContractError, ProviderRateLimitError
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import StructuredGenerationProvider
from ai_agent_platform.services.classification_service import ClassificationService


class RecordingProvider(StructuredGenerationProvider):
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        self.prompts.append(prompt)
        return schema.model_validate({"label": "bug"})


class FailingProvider(StructuredGenerationProvider):
    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_classify_returns_label() -> None:
    service = ClassificationService(FakeLLMProvider(structured='{"label": "bug"}'))
    assert service.classify("Meu app não abre", ["bug", "pergunta"]) == "bug"


def test_classify_rejects_label_outside_list() -> None:
    service = ClassificationService(FakeLLMProvider(structured='{"label": "spam"}'))
    with pytest.raises(ContractError):
        service.classify("Meu app não abre", ["bug"])


def test_classify_keeps_case_sensitive_decision() -> None:
    service = ClassificationService(FakeLLMProvider(structured='{"label": "Bug"}'))
    with pytest.raises(ContractError):
        service.classify("Meu app não abre", ["bug"])


def test_classify_rejects_invalid_structured_output() -> None:
    service = ClassificationService(FakeLLMProvider(structured="não é json"))
    with pytest.raises(ContractError):
        service.classify("Meu app não abre", ["bug"])


def test_classify_builds_prompt_before_calling_provider() -> None:
    provider = RecordingProvider()
    ClassificationService(provider).classify("Meu app não abre", ["bug"])
    assert len(provider.prompts) == 1
    assert "Meu app não abre" in provider.prompts[0]
    assert "bug" in provider.prompts[0]


def test_classify_propagates_provider_failure() -> None:
    with pytest.raises(ProviderRateLimitError):
        ClassificationService(FailingProvider()).classify("Meu app não abre", ["bug"])
