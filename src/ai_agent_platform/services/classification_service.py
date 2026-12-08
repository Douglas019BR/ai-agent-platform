from ai_agent_platform.classify import build_classify_prompt, parse_classification
from ai_agent_platform.providers.protocols import LLMProvider


class ClassificationService:
    def __init__(self, provider: LLMProvider) -> None:
        self._provider = provider

    def classify(self, text: str, labels: list[str]) -> str:
        prompt = build_classify_prompt(text, labels)
        return parse_classification(self._provider.generate(prompt), labels)
