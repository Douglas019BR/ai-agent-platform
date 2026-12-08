from typing import Protocol

from pydantic import BaseModel


class TextGenerationProvider(Protocol):
    def generate(self, prompt: str) -> str: ...


class StructuredGenerationProvider(Protocol):
    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T: ...


class LLMProvider(TextGenerationProvider, StructuredGenerationProvider, Protocol): ...
