import keyword
import math
import re
from datetime import date
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, Field

_DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")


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


def _iso_date(value: object) -> object:
    if value is None:
        return value
    if not isinstance(value, str) or not _DATE_PATTERN.fullmatch(value):
        raise ValueError("data deve estar no formato AAAA-MM-DD")
    date.fromisoformat(value)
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
IsoDate = Annotated[date, BeforeValidator(_iso_date)]


def _finite(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("número deve ser finito")
    return value


FiniteFloat = Annotated[float, AfterValidator(_finite)]
