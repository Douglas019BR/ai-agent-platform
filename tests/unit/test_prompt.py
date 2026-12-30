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


def test_prompt_rejects_slash_in_name() -> None:
    with pytest.raises(ValidationError):
        Prompt(id=uuid4(), name="a/b", content="conteúdo sintético")
