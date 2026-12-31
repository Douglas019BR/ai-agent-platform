from uuid import uuid4

import pytest
from pydantic import ValidationError

from ai_agent_platform.domain.models.prompt import Prompt


def test_prompt_starts_active() -> None:
    prompt = Prompt(id=uuid4(), name="exemplo", content="conteúdo sintético")
    assert prompt.deleted_at is None


def test_prompt_rejects_blank_name() -> None:
    with pytest.raises(ValidationError):
        Prompt(id=uuid4(), name="", content="conteúdo sintético")


@pytest.mark.parametrize("name", ["a/b", ".", "..", "__reservado__", "é" * 751])
def test_prompt_rejects_firestore_invalid_document_ids(name: str) -> None:
    with pytest.raises(ValidationError):
        Prompt(id=uuid4(), name=name, content="conteúdo sintético")


@pytest.mark.parametrize("name", ["a__b", "a" * 1500])
def test_prompt_accepts_valid_document_ids(name: str) -> None:
    assert Prompt(id=uuid4(), name=name, content="conteúdo sintético").name == name
