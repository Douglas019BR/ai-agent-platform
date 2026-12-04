import keyword
from typing import Annotated

from pydantic import AfterValidator, Field


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("não pode estar em branco")
    return value


def _is_field_name(value: str) -> str:
    if (
        not value.isidentifier()
        or keyword.iskeyword(value)
        or value.startswith("model_")
        or value.startswith("_")
    ):
        raise ValueError("nome de campo inválido")
    return value


NonBlankStr = Annotated[str, Field(min_length=1), AfterValidator(_not_blank)]
TextStr = Annotated[
    str, Field(min_length=1, max_length=4000), AfterValidator(_not_blank)
]
LabelStr = Annotated[
    str, Field(min_length=1, max_length=64), AfterValidator(_not_blank)
]
IdentifierStr = Annotated[
    str, Field(min_length=1, max_length=64), AfterValidator(_is_field_name)
]
