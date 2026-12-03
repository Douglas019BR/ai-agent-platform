from ai_agent_platform.schemas.extract import ExtractedTicket
from ai_agent_platform.structured import parse_structured

_INSTRUCTIONS = (
    "Extraia um ticket de suporte do texto informado. "
    "Responda somente com JSON válido, sem cercas de código, contendo as chaves: "
    "title (string), priority (baixa, media ou alta), "
    "deadline (AAAA-MM-DD ou null) e tags (lista de strings)."
)


def build_extract_prompt(text: str) -> str:
    return f"{_INSTRUCTIONS}\n\nTexto: {text}"


def parse_extraction(text: str) -> ExtractedTicket:
    return parse_structured(text, ExtractedTicket)
