from collections.abc import Mapping

from pydantic import BaseModel

from ai_agent_platform.extract import build_extract_prompt, parse_extraction
from ai_agent_platform.providers.protocols import LLMProvider


class ExtractionService:
    def __init__(self, provider: LLMProvider) -> None:
        self._provider = provider

    def extract(self, text: str, fields: Mapping[str, str]) -> BaseModel:
        prompt = build_extract_prompt(text, fields)
        return parse_extraction(self._provider.generate(prompt), fields)
