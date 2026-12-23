## 2026-12-23 (Semana 3, Passo 0 — fechar contrato do repositório)

- Entreguei: em `InMemoryPromptRepository`, `delete` repetido no mesmo id passa a levantar `PromptNotFoundError` (não idempotente, preserva o `deleted_at` original) e `save` passa a ressuscitar (grava sempre com `deleted_at=None`), ambos via `model_copy`. `delete` deixou de delegar a gravação ao `save` e escreve direto em `self._items`. Dois testes novos no contrato (delete duplo, save ressuscita), mantendo a parametrização por factory; testes de service e API cobrem o 404 no segundo DELETE.
- Verifiquei com: `uv run ruff format --check src tests scripts`, `uv run ruff check src tests scripts`, `uv run mypy` strict, `uv run pytest -q` (181 passed), `uv run python scripts/secret_scan.py`, `uv run python scripts/check_architecture.py`, `uv run codespell src tests scripts` e `uv run python -m ai_agent_platform.demo_offline` — todos verdes.
- Decisão/dúvida: delete não idempotente; save ressuscita; `created_at`/`updated_at` adiados. Nome de apagado continua reutilizável (unicidade sobre ativos via `list()`). "Save ressuscita" ainda não é alcançável pela API (não há PUT); existe para fechar o contrato antes do Firestore. Risco registrado: `test_delete_is_soft` fixa `_FIXED_NOW` e precisará ser relaxado quando a factory do Firestore entrar.
- Próximo passo: revisão do `deepseek-flash`; depois Passo 1 (modelagem de coleção/documento e trade-offs), ainda sem Firestore.

## 2026-12-23 (Semana 3, Passo 1 — modelagem Firestore)

- Entreguei: atualização do ADR-0003 com o modelo de dados proposto (coleção `prompts`, document id `str(UUID)`, documento espelhando `Prompt` com `deleted_at` explícito), mapa consultas×índices (sem índice composto, `list()` sem ordem prometida), tabela expandida de trade-offs Firestore/DynamoDB/Cosmos DB e o rumo de mover a unicidade de nome para o repositório (documento-guarda transacional). Nenhum código de produção alterado.
- Verifiquei com: `git diff --check` e conferência de que `src/` não mudou; guardrails seguem verdes (181 passed no Passo 0).
- Decisão/dúvida: coleção `prompts`; unicidade como invariante de persistência (detalhe adiado para a implementação); documento espelha `Prompt`; `list()` não promete ordem; ADR atualizado agora. `created_at`/`updated_at` e `casefold` continuam adiados.
- Próximo passo: revisão do `deepseek-flash`; depois implementar `FirestorePromptRepository` com emulador e transação de unicidade.
