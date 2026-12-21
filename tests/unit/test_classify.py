import pytest

from ai_agent_platform.errors import ContractError
from ai_agent_platform.tasks.classify import (
    build_classify_prompt,
    parse_classification,
)

_LABELS = ["bug", "pergunta", "reclamacao"]


def test_build_prompt_includes_text_and_labels() -> None:
    prompt = build_classify_prompt("Meu app não abre", _LABELS)
    assert "Meu app não abre" in prompt
    for label in _LABELS:
        assert label in prompt


def test_parse_valid_label() -> None:
    assert parse_classification('{"label": "bug"}', _LABELS) == "bug"


def test_label_outside_list_is_rejected() -> None:
    with pytest.raises(ContractError, match="rótulo"):
        parse_classification('{"label": "spam"}', _LABELS)


def test_invalid_json_is_rejected() -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_classification("não é json", _LABELS)


def test_label_match_is_case_sensitive() -> None:
    with pytest.raises(ContractError, match="rótulo"):
        parse_classification('{"label": "Bug"}', ["bug"])


def test_duplicate_labels_are_accepted() -> None:
    assert parse_classification('{"label": "bug"}', ["bug", "bug"]) == "bug"
