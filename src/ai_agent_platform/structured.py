import json
from typing import Any

from pydantic import BaseModel

from ai_agent_platform.errors import ContractError


def decode_json(text: str) -> Any:
    candidate = text.strip()
    if candidate.startswith("```"):
        lines = candidate.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        candidate = "\n".join(lines)
    return json.loads(candidate)


def parse_structured[T: BaseModel](text: str, model: type[T]) -> T:
    try:
        return model.model_validate(decode_json(text))
    except (ValueError, TypeError, RecursionError):
        raise ContractError(
            "A saída do provedor não atende ao contrato esperado."
        ) from None
