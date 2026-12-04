import json

import pytest

from ai_agent_platform.errors import ContractError
from ai_agent_platform.extract import build_extract_prompt, parse_extraction

_PAYLOAD = {
    "title": "Falha no login",
    "priority": "alta",
    "deadline": "2026-12-10",
    "tags": ["login"],
}
_FIELDS = {"nome": "string", "idade": "int", "profissao": "string"}
_DYNAMIC = {"nome": "João", "idade": 32, "profissao": "TI"}


def test_build_prompt_includes_text() -> None:
    assert "Falha no login" in build_extract_prompt("Falha no login")


def test_build_prompt_with_fields_includes_names_and_types() -> None:
    prompt = build_extract_prompt("João tem 32 anos e trabalha com TI", _FIELDS)
    assert "nome (string)" in prompt
    assert "idade (int)" in prompt
    assert "profissao (string)" in prompt


def test_parse_valid_json() -> None:
    ticket = parse_extraction(json.dumps(_PAYLOAD))
    assert ticket.title == "Falha no login"
    assert ticket.priority == "alta"
    assert ticket.deadline is not None
    assert ticket.deadline.isoformat() == "2026-12-10"
    assert ticket.tags == ["login"]


def test_parse_fenced_json() -> None:
    ticket = parse_extraction(f"```json\n{json.dumps(_PAYLOAD)}\n```")
    assert ticket.title == "Falha no login"


def test_parse_dynamic_fields() -> None:
    result = parse_extraction(json.dumps(_DYNAMIC), _FIELDS)
    assert result.model_dump() == _DYNAMIC


def test_dynamic_fields_coerce_numeric_string() -> None:
    output = '{"nome": "João", "idade": "32", "profissao": "TI"}'
    assert parse_extraction(output, _FIELDS).model_dump() == _DYNAMIC


@pytest.mark.parametrize(
    "output",
    [
        json.dumps({**_DYNAMIC, "extra": "x"}),
        json.dumps({"nome": "João", "idade": 32}),
        json.dumps({**_DYNAMIC, "idade": "trinta"}),
    ],
)
def test_dynamic_invalid_contract_is_rejected(output: str) -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction(output, _FIELDS)


@pytest.mark.parametrize(
    "output",
    [
        "não é json",
        json.dumps({"title": "Falha no login"}),
        json.dumps({**_PAYLOAD, "priority": "urgente"}),
        json.dumps({**_PAYLOAD, "deadline": "10/12/2026"}),
    ],
)
def test_invalid_contract_is_rejected(output: str) -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction(output)


def test_excessive_nesting_is_controlled() -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction("[" * 2000 + "]" * 2000)
