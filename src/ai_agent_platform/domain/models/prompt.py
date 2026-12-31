import re
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field

_RESERVED_NAME = re.compile(r"^__.*__$")
_MAX_DOC_ID_BYTES = 1500


def _valid_document_id(value: str) -> str:
    if "/" in value:
        raise ValueError("nome não pode conter '/'")
    if value in {".", ".."} or _RESERVED_NAME.fullmatch(value):
        raise ValueError("nome reservado do Firestore")
    if len(value.encode("utf-8")) > _MAX_DOC_ID_BYTES:
        raise ValueError("nome acima de 1500 bytes UTF-8")
    return value


class Prompt(BaseModel):
    id: UUID
    name: Annotated[str, Field(min_length=1), AfterValidator(_valid_document_id)]
    content: str = Field(min_length=1)
    deleted_at: datetime | None = None
