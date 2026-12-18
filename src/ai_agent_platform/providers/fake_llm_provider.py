from typing import cast

from pydantic import BaseModel

from ai_agent_platform.errors import ContractError
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.structured import parse_structured


class FakeLLMProvider(LLMProvider):
    def __init__(
        self,
        response: str = "resposta fake determinística",
        structured: str | BaseModel | None = None,
    ) -> None:
        self._response = response
        self._structured = structured

    def generate(self, prompt: str) -> str:
        return self._response

    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        if self._structured is None:
            raise ContractError("FakeLLMProvider sem structured output configurado.")
        if isinstance(self._structured, BaseModel):
            return cast(T, self._structured)
        return parse_structured(self._structured, schema)
