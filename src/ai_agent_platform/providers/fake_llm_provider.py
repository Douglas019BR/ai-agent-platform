from ai_agent_platform.providers.protocols import LLMProvider


class FakeLLMProvider(LLMProvider):
    def __init__(self, response: str = "resposta fake determinística") -> None:
        self._response = response

    def generate(self, prompt: str) -> str:
        return self._response
