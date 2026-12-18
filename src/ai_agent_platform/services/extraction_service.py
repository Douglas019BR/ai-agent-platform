from collections.abc import Mapping

from pydantic import BaseModel

from ai_agent_platform.providers.protocols import StructuredGenerationProvider
from ai_agent_platform.structured import parse_structured
from ai_agent_platform.tasks.extract import build_extract_prompt, build_extraction_model


class ExtractionService:
    def __init__(self, provider: StructuredGenerationProvider) -> None:
        self._provider = provider

    def extract(self, text: str, fields: Mapping[str, str]) -> BaseModel:
        prompt = build_extract_prompt(text, fields)
        provider_schema = build_extraction_model(fields, forbid_extra=False)
        result = self._provider.generate_structured(prompt, provider_schema)
        return parse_structured(
            result.model_dump_json(), build_extraction_model(fields)
        )
