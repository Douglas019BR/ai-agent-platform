from ai_agent_platform.classify import build_classify_prompt, validate_label
from ai_agent_platform.providers.protocols import StructuredGenerationProvider
from ai_agent_platform.schemas.classify import ClassifyResponse


class ClassificationService:
    def __init__(self, provider: StructuredGenerationProvider) -> None:
        self._provider = provider

    def classify(self, text: str, labels: list[str]) -> str:
        prompt = build_classify_prompt(text, labels)
        result = self._provider.generate_structured(prompt, ClassifyResponse)
        return validate_label(result.label, labels)
