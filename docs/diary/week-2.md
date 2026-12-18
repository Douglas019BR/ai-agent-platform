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

## 2026-12-07 (decisões de escopo)

- Decisão/dúvida: o usuário reforçou que **Firestore não entra na Semana 2**. Nenhum `FirestorePromptRepository`, emulador, `FIRESTORE_EMULATOR_HOST` ou persistência real nesta semana; `PromptRepository`/`PromptService` ficam exercitados apenas com a implementação em memória.
- Decisão/dúvida: após discussão sobre `plano-estudos.md` (resultado esperado assíncrono) e `ADR-0001` (sync nesta semana), o usuário decidiu **manter o desenho síncrono** em portas, services e rotas `def`. Migração para cliente `aio`, `asyncio.wait_for`, deadline e cancelamento cooperativo fica para passo posterior, documentada como pendência.

## 2026-12-07 (Semana 2, Passo 6 — PromptService e rotas /prompts)

- Entreguei: `DuplicatePromptNameError`, `PromptService` (id gerado no service, unicidade de nome entre ativos), schemas `PromptCreateRequest`/`PromptResponse`, rotas `POST/GET/GET{id}/DELETE /prompts` com 201/200/404/409/204, handlers de domínio e injeção via `get_prompt_repository`/`get_prompt_service`. `create_app` ganhou parâmetro opcional `prompt_repository`; chamadores atuais seguem válidos. Nenhum Firestore, emulador ou variável de persistência.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (165 passed), `uv run python scripts/secret_scan.py` e `uv run python -m ai_agent_platform.demo_offline` — todos verdes; `_safe_loc` passou a reconhecer `name`, `content` e `prompt_id` no `loc` dos 422.
- Decisão/dúvida: todas as recomendações aprovadas, exceto `GET` de prompt apagado: por decisão do usuário retorna **200 com `deleted_at` preenchido**, enquanto `list` continua excluindo apagados. Repositório em memória compartilhado em `app.state`; sem lock (risco de check-then-act documentado, para ser resolvido transacionalmente com Firestore na Semana 3). Resposta plana, sem envelope.
- Próximo passo: verificação, revisão do `deepseek-flash` e commit no PR #2; CodeRabbit apenas na revisão final do PR.

## 2026-12-07 (fechamento da Semana 2)

- Entreguei: ADR-0003 de persistência (Firestore/DynamoDB/Cosmos, somente desenho), `scripts/check_architecture.py` com teste e passo no CI, `codespell` como guardrail de typo com lista de exceções para português, e esta retrospectiva. Após revisão, o guardrail de imports foi reforçado para `from pacote import submodulo`, `firebase_admin` e o prefixo `repositories.memory_`.
- Verifiquei: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (174 passed), `uv run python scripts/secret_scan.py`, `uv run python scripts/check_architecture.py`, `uv run codespell src tests scripts` e `uv run python -m ai_agent_platform.demo_offline` — todos verdes.
- Funcionou: `PromptRepository`/`InMemory`/contract tests, `PromptService` + rotas `/prompts`, services de LLM, portas segregadas com `response_schema` nativo e fallback, validação de config/jitter, `null` na extração e documentos unificados.
- Difícil: conciliar a meta "API assíncrona" do plano com a decisão de manter sync; o `response_schema` nativo validado só com fake; o `GET` de soft-deletado retornando 200 com `deleted_at` por decisão do usuário; duplicidade de nome com `list()` em memória (race check-then-act).
- Pendências: Firestore + emulador (Semana 3), migração async com deadline/cancelamento, normalização de labels com `casefold`, chave real e modelo gratuito não validados.
- Próximo passo: revisão do `deepseek-flash`, commit e push no PR #2, depois `full review` do CodeRabbit conforme decisão do usuário.

## 2026-12-07 (organização: pacote `tasks`)

- Entreguei: `classify.py` e `extract.py` movidos para `src/ai_agent_platform/tasks/`, com `tasks/__init__.py`; imports atualizados em services e testes puros. `structured.py` e `errors.py` permanecem compartilhados na raiz, pois são usados também pelos providers. `check_architecture.py` passou a varrer `tasks/` também.
- Decisão/dúvida: o usuário escolheu um pacote explícito para as funções puras de caso de uso (montagem de prompt + validação de saída), deixando a raiz apenas para composition root e demos. Nenhuma mudança de comportamento.
- Próximo passo: verificação, revisão do `deepseek-flash` e commit no PR #2.

## 2026-12-13 (correção do response_schema nativo)

- Entreguei: `build_extraction_model(fields, forbid_extra=False)` para o schema enviado ao Gemini e o modelo com `extra="forbid"` apenas na validação final em `ExtractionService`. Diagnóstico com chave real mostrou `400 INVALID_ARGUMENT: Unknown name "additional_properties"` causado por `ConfigDict(extra="forbid")` no schema nativo.
- Decisão/dúvida: o usuário aceitou que chaves extras retornadas pelo modelo sejam **ignoradas** no caminho nativo (o SDK usa `extra="ignore"`); `extra="allow"` é recusado pelo SDK e `extra="forbid"` é recusado pela API Developer. Campos obrigatórios, tipos, datas e números finitos continuam gerando `ContractError`. README e ADR-0002 atualizados; testes ajustados para o novo contrato.
- Verificação: guardrails locais verdes; o próximo passo é repetir o `curl` real de `/extract` com `date`/`float` para confirmar `200`.
- Próximo passo: validação real com a chave e, se aprovada, atualizar a limitação do README.
