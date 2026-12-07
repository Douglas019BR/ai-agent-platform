## 2026-12-07 (Semana 2, Passo 0 — floats finitos)

- Entreguei: `FiniteFloat` em `schemas/common.py` com `AfterValidator(math.isfinite)`, aplicado a `_TYPE_MAP["float"]` em `extract.py`. Testes de `NaN`/`Infinity` (tokens JSON e strings) e caso positivo `2.5`, no parse e no endpoint.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (101 passed) e `uv run python scripts/secret_scan.py` — todos verdes.
- Decisão/dúvida: correção do finding trivial deixado pelo CodeRabbit no PR #1. Como `ValidationError` herda de `ValueError`, a rejeição do `AfterValidator` cai no `ContractError` → 502 sem ecoar saída bruta. `json.loads` aceita os tokens e o Pydantic lax coage strings, por isso o validador roda depois da conversão.
- Próximo passo: modelo `Prompt`, `PromptRepository`, `InMemoryPromptRepository` e contract test.
