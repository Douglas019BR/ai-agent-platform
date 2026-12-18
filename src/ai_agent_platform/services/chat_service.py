from ai_agent_platform.providers.protocols import TextGenerationProvider


class ChatService:
    def __init__(self, provider: TextGenerationProvider) -> None:
        self._provider = provider

    def reply(self, message: str) -> str:
        return self._provider.generate(message)
