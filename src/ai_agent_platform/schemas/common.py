from typing import Annotated

from pydantic import AfterValidator, Field


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("não pode estar em branco")
    return value


NonBlankStr = Annotated[str, Field(min_length=1), AfterValidator(_not_blank)]
