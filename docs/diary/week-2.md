## 2026-12-07 (Semana 2, Passo 0 — floats finitos)

- Entreguei: `FiniteFloat` em `schemas/common.py` com `AfterValidator(math.isfinite)`, aplicado a `_TYPE_MAP["float"]` em `extract.py`. Testes de `NaN`/`Infinity` (tokens JSON e strings) e caso positivo `2.5`, no parse e no endpoint.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (101 passed) e `uv run python scripts/secret_scan.py` — todos verdes.
- Decisão/dúvida: correção do finding trivial deixado pelo CodeRabbit no PR #1. Como `ValidationError` herda de `ValueError`, a rejeição do `AfterValidator` cai no `ContractError` → 502 sem ecoar saída bruta. `json.loads` aceita os tokens e o Pydantic lax coage strings, por isso o validador roda depois da conversão.
- Próximo passo: modelo `Prompt`, `PromptRepository`, `InMemoryPromptRepository` e contract test.

## 2026-12-07 (Semana 2, Passo 1 — PromptRepository)

- Entreguei: `domain/models/prompt.py` (`id: UUID`, `name`, `content`, `deleted_at: datetime | None`), `domain/errors.py` (`PromptNotFoundError`), `domain/protocols.py` (`PromptRepository` com `save -> None`, `get`, `list`, `delete`), `repositories/memory_prompt_repository.py` com soft delete e clock injetável, e `tests/contract/test_prompt_repository_contract.py` com 7 comportamentos parametrizados por factory. `tests/unit/test_prompt.py` cobre a validação mínima do modelo.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (110 passed) e `uv run python scripts/secret_scan.py` — todos verdes.
- Decisão/dúvida: decisões do usuário — `UUID` (com conversão futura para document id do Firestore), CRUD com `delete`, `save -> None`, `PromptNotFoundError`, erro em `domain/errors.py`. Soft delete por decisão do usuário: `deleted_at` preenchido por clock injetável; `get` devolve apagados, `list` exclui; `delete` em id ausente levanta `PromptNotFoundError`. `LLMProvider` permanece em `providers/protocols.py`; `PromptService`, `settings.py` e Firestore ficam para passos seguintes. Registrado como detalhes além do mínimo do plano da Semana 2.
- Próximo passo: revisão do `deepseek-flash`, push da branch e abertura do PR com revisão do CodeRabbit.

## 2026-12-07 (Semana 2, Passo 2 — null na extração)

- Entreguei: `parse_extraction` monta campos com `(_TYPE_MAP[field_type] | None, ...)`, mantendo `...` para chave obrigatória; prompt passa a exigir todas as chaves, `null` para dados ausentes e proibição de inventar valores. Testes de `null` para todos os cinco tipos, caso com irmãos presentes e dois testes de API.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (118 passed) e `uv run python scripts/secret_scan.py` — todos verdes.
- Decisão/dúvida: `null` aceito em todos os tipos por decisão do usuário; coerção lax mantida (decisão de `strict=True` fica separada); resposta plana mantida; services entram em frente separada. Trabalho aplicado na mesma branch `week-2-architecture`/PR #2, conforme decisão do usuário. A fusão dos documentos de estudo foi commitada em `main` antes desta mudança.
- Próximo passo: revisão do `deepseek-flash` e push para o PR #2; depois Service Layer.

## 2026-12-07 (Semana 2, Passo 3 — Service Layer)

- Entreguei: `services/` com `ChatService`, `ClassificationService` e `ExtractionService` orquestrando as funções puras existentes; `main.py` passou a resolver cada service via `Depends(get_*_service)`, encadeado em `get_provider`, mantendo `dependency_overrides` como ponto de injeção. Novos testes unitários dos três services com fakes e `RecordingProvider`.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (130 passed), `uv run python scripts/secret_scan.py` e `uv run python -m ai_agent_platform.demo_offline` — todos verdes, com os mesmos 200/429/502.
- Decisão/dúvida: `ChatService` criado como pass-through **por design**, para uniformidade entre rotas; normalização de labels com `casefold` fica para passo próprio (mantém decisão case-sensitive da Semana 1); `generate_structured` também fica para passo próprio, com implementação nativa no Gemini. `LLMProvider` inalterado neste passo. O commit de documentos de `main` foi mesclado nesta branch.
- Próximo passo: revisão do `deepseek-flash`, commit no PR #2 e, depois, introduzir a porta estruturada com `response_schema` nativo.

## 2026-12-07 (Semana 2, Passo 4 — generate_structured)

- Entreguei: portas segregadas `TextGenerationProvider` e `StructuredGenerationProvider`, com `LLMProvider` herdando ambas; `GeminiProvider.generate_structured` usa `GenerateContentConfig(response_mime_type="application/json", response_schema=schema)`, prefere `response.parsed` e cai em `parse_structured` no fallback; `FakeLLMProvider` ganhou `structured` e valida via Pydantic. `ChatService` depende só da porta textual; os services de classify/extract usam a porta estruturada. Fakes de teste e demo adaptados às capacidades que usam.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (134 passed), `uv run python scripts/secret_scan.py` e `uv run python -m ai_agent_platform.demo_offline` (200/429/502 inalterados) — todos verdes.
- Decisão/dúvida: portas segregadas em vez de interface monolítica; services de classify/extract passaram a consumir `generate_structured`; `parse_structured` mantido como validação final (campos obrigatórios, `null`, `extra="forbid"`, `FiniteFloat`/`IsoDate`); fake valida o JSON; nenhum erro novo de "sem suporte" — a capacidade é expressa pelo Protocol. `response_schema` nativo foi testado só com cliente fake: a chave real segue não validada. README e ADR-0002 atualizados.
- Próximo passo: revisão do `deepseek-flash`, commit no PR #2; depois, normalização de labels ou config tipada, conforme decisão futura. CodeRabbit será chamado apenas na revisão final do PR.

## 2026-12-07 (Semana 2, Passo 5 — configuração e retry)

- Entreguei: validação no construtor de `GeminiProvider` (`max_attempts` 1-10, `backoff_seconds` 0-60 finito, `timeout_ms` 1-300000), `ProviderConfigurationError` como irmã de `ProviderError` (startup, sem handler HTTP), `jitter: Callable[[float], float]` com padrão identidade, `_build_client` passando a lançar erro de configuração em vez de autenticação. Testes de limites, jitter e falha de construção do client.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (148 passed), `uv run python scripts/secret_scan.py` e `uv run python -m ai_agent_platform.demo_offline` — todos verdes.
- Decisão/dúvida: todas as recomendações aprovadas pelo usuário: validação no construtor (sem `settings.py` agora), erro de config sem handler, jitter injetável com identidade, deadline total apenas documentado (~93s no pior caso), timeout fora do retry e sem `close()` no client. README atualizado com a política, o motivo dos dois backends HTTP e o lifecycle do client. `bool` como `max_attempts` não foi tratado (mypy desencoraja); registrado como nota.
- Próximo passo: revisão do `deepseek-flash` e commit no PR #2; depois, normalização de labels ou config tipada.
