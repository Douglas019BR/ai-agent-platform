import pytest

from ai_agent_platform.errors import ProviderRateLimitError
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.protocols import TextGenerationProvider
from ai_agent_platform.services.chat_service import ChatService


class FailingProvider(TextGenerationProvider):
    def generate(self, prompt: str) -> str:
        raise ProviderRateLimitError("Limite de requisições do provedor excedido.")


def test_reply_returns_provider_text_verbatim() -> None:
    service = ChatService(FakeLLMProvider("resposta fake determinística"))
    assert service.reply("Explique RAG") == "resposta fake determinística"


def test_reply_propagates_provider_failure() -> None:
    with pytest.raises(ProviderRateLimitError):
        ChatService(FailingProvider()).reply("teste")
