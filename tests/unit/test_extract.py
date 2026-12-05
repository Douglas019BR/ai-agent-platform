import json
from datetime import date

import pytest

from ai_agent_platform.errors import ContractError
from ai_agent_platform.extract import build_extract_prompt, parse_extraction

_FIELDS = {"nome": "string", "idade": "int", "profissao": "string"}
_DYNAMIC = {"nome": "João", "idade": 32, "profissao": "TI"}
_DATE_FIELDS = {"nome": "string", "nascimento": "date"}


def test_build_prompt_includes_names_and_types() -> None:
    prompt = build_extract_prompt("João tem 32 anos e trabalha com TI", _FIELDS)
    assert "nome (string)" in prompt
    assert "idade (int)" in prompt
    assert "profissao (string)" in prompt
    assert "AAAA-MM-DD" in prompt


def test_parse_dynamic_fields() -> None:
    result = parse_extraction(json.dumps(_DYNAMIC), _FIELDS)
    assert result.model_dump() == _DYNAMIC


def test_dynamic_fields_coerce_numeric_string() -> None:
    output = '{"nome": "João", "idade": "32", "profissao": "TI"}'
    assert parse_extraction(output, _FIELDS).model_dump() == _DYNAMIC


def test_iso_date_string_is_parsed() -> None:
    output = '{"nome": "João", "nascimento": "2026-12-10"}'
    result = parse_extraction(output, _DATE_FIELDS)
    assert result.model_dump()["nascimento"] == date(2026, 12, 10)


@pytest.mark.parametrize(
    "output",
    [
        '{"nome": "João", "nascimento": 0}',
        '{"nome": "João", "nascimento": "10/12/2026"}',
    ],
)
def test_non_iso_date_is_rejected(output: str) -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction(output, _DATE_FIELDS)


@pytest.mark.parametrize(
    "output",
    [
        json.dumps({**_DYNAMIC, "extra": "x"}),
        json.dumps({"nome": "João", "idade": 32}),
        json.dumps({**_DYNAMIC, "idade": "trinta"}),
        "não é json",
    ],
)
def test_invalid_contract_is_rejected(output: str) -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction(output, _FIELDS)


def test_excessive_nesting_is_controlled() -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction("[" * 2000 + "]" * 2000, _FIELDS)
