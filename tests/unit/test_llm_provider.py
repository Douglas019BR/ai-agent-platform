from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import LLMProvider


def test_fake_provider_is_deterministic() -> None:
    provider: LLMProvider = FakeLLMProvider()
    first = provider.generate("primeira pergunta")
    second = provider.generate("segunda pergunta")
    assert first == second


def test_fake_provider_returns_configured_response() -> None:
    provider: LLMProvider = FakeLLMProvider("resposta configurada")
    assert provider.generate("qualquer") == "resposta configurada"
