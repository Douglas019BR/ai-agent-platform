import json
from datetime import date

import pytest

from ai_agent_platform.errors import ContractError
from ai_agent_platform.tasks.extract import (
    build_extract_prompt,
    build_extraction_model,
    parse_extraction,
)

_FIELDS = {"nome": "string", "idade": "int", "profissao": "string"}
_DYNAMIC = {"nome": "João", "idade": 32, "profissao": "TI"}
_DATE_FIELDS = {"nome": "string", "nascimento": "date"}
_FLOAT_FIELDS = {"media": "float"}


def test_build_prompt_includes_names_and_types() -> None:
    prompt = build_extract_prompt("João tem 32 anos e trabalha com TI", _FIELDS)
    assert "nome (string)" in prompt
    assert "idade (int)" in prompt
    assert "profissao (string)" in prompt
    assert "AAAA-MM-DD" in prompt
    assert "null" in prompt
    assert "não invente" in prompt


def test_provider_schema_ignores_extra_keys() -> None:
    model = build_extraction_model({"nome": "string"}, forbid_extra=False)
    result = model.model_validate({"nome": "João", "extra": "x"})
    assert result.model_dump() == {"nome": "João"}


def test_validation_model_forbids_extra_keys() -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction('{"nome": "João", "extra": "x"}', {"nome": "string"})


def test_parse_dynamic_fields() -> None:
    result = parse_extraction(json.dumps(_DYNAMIC), _FIELDS)
    assert result.model_dump() == _DYNAMIC


@pytest.mark.parametrize(
    ("fields", "output", "expected"),
    [
        ({"nome": "string"}, '{"nome": null}', {"nome": None}),
        ({"idade": "int"}, '{"idade": null}', {"idade": None}),
        ({"media": "float"}, '{"media": null}', {"media": None}),
        ({"ativo": "bool"}, '{"ativo": null}', {"ativo": None}),
        ({"nascimento": "date"}, '{"nascimento": null}', {"nascimento": None}),
    ],
)
def test_null_accepted_per_type(
    fields: dict[str, str], output: str, expected: dict[str, object]
) -> None:
    assert parse_extraction(output, fields).model_dump() == expected


def test_null_with_present_siblings() -> None:
    output = '{"nome": "João", "idade": null, "profissao": null}'
    assert parse_extraction(output, _FIELDS).model_dump() == {
        "nome": "João",
        "idade": None,
        "profissao": None,
    }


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


@pytest.mark.parametrize(
    "output",
    [
        '{"media": NaN}',
        '{"media": Infinity}',
        '{"media": -Infinity}',
        '{"media": "NaN"}',
        '{"media": "Infinity"}',
    ],
)
def test_non_finite_float_is_rejected(output: str) -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction(output, _FLOAT_FIELDS)


def test_finite_float_is_accepted() -> None:
    result = parse_extraction('{"media": 2.5}', _FLOAT_FIELDS)
    assert result.model_dump() == {"media": 2.5}


def test_excessive_nesting_is_controlled() -> None:
    with pytest.raises(ContractError, match="contrato"):
        parse_extraction("[" * 2000 + "]" * 2000, _FIELDS)
