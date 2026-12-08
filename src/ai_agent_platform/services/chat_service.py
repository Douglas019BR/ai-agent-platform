from ai_agent_platform.providers.protocols import LLMProvider


class ChatService:
    def __init__(self, provider: LLMProvider) -> None:
        self._provider = provider

    def reply(self, message: str) -> str:
        return self._provider.generate(message)
