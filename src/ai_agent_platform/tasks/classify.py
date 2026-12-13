from ai_agent_platform.errors import ContractError
from ai_agent_platform.schemas.classify import ClassifyResponse
from ai_agent_platform.structured import parse_structured


def build_classify_prompt(text: str, labels: list[str]) -> str:
    options = ", ".join(labels)
    return (
        "Classifique o texto a seguir escolhendo SOMENTE um dos rótulos permitidos. "
        f"Rótulos permitidos: [{options}]. "
        "Responda somente com JSON válido, sem cercas de código, "
        'no formato {"label": "..."}.\n\n'
        f"Texto: {text}"
    )


def validate_label(label: str, labels: list[str]) -> str:
    if label not in labels:
        raise ContractError("O rótulo retornado não está na lista permitida.")
    return label


def parse_classification(text: str, labels: list[str]) -> str:
    result = parse_structured(text, ClassifyResponse)
    return validate_label(result.label, labels)
