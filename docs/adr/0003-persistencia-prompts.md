# ADR-0003: Persistência de prompts — Firestore como trilha principal

- Status: Aceito (desenho concluído no Dia 1; implementação na Semana 3)
- Data: 2026-12-07 (atualizado 2026-12-23)
- Decisores: usuário; `deepseek-v4-pro` planejou

## Contexto

A Semana 2 entregou `PromptRepository` (Protocol), `InMemoryPromptRepository`, `PromptService` e as rotas `/prompts` usando apenas memória. Não há persistência real: os dados são perdidos ao reiniciar o processo, conforme registrado no README. O `plano-estudos.md` define GCP/Firestore como trilha principal, com AWS e Azure como mapeamentos conceituais.

## Decisão

Desenho original (Dia 1): o repositório usava somente `InMemoryPromptRepository`, sem SDK de nuvem, e `FirestorePromptRepository` entraria na Semana 3 com emulador local. Estado atual (fim da Semana 3): `build_prompt_repository` em `src/ai_agent_platform/container.py` seleciona `FirestorePromptRepository` quando `FIRESTORE_EMULATOR_HOST` está configurado (com projeto `demo-*`), mantendo `InMemoryPromptRepository` como padrão e alternativa sem emulador.

## Modelo de dados proposto

O desenho parte das três leituras exigidas por `PromptRepository`: `get(prompt_id)`, `list()` de ativos e a verificação de unicidade de nome.

- **Coleção:** `prompts`.
- **Document id:** `str(prompt.id)` (UUID canônico). O `Prompt` já nasce com `id: UUID` no service; definir o id nós mesmos casa com o domínio e torna `get` uma leitura direta, não um scan.
- **Campos do documento:** espelham `Prompt` — `name` (string), `content` (string), `deleted_at` (Timestamp ou `null`). `created_at`/`updated_at` ficam de fora (decisão do Passo 0).
- **Escrita explícita de `deleted_at`:** gravar `null` quando ativo (em vez de omitir o campo), para que o filtro `deleted_at == null` seja previsível; confirmar o comportamento no emulador na implementação.

Documento sintético de exemplo (id `6d1f0c2e-9b3a-4c7e-8a5f-2d4e7f0a1b3c`):

```json
{
  "name": "resumo-ticket-ficticio",
  "content": "Resuma o chamado {{ticket}} em até 3 linhas.",
  "deleted_at": null
}
```

Após um `DELETE` (soft delete), `deleted_at` passa a conter o Timestamp; o documento permanece, para que `get` continue devolvendo apagados (decisão da Semana 2).

## Consultas e índices

| Consulta real | Expressão Firestore | Índice |
|---|---|---|
| `get(prompt_id)` | leitura direta em `prompts/{str(id)}` | nenhum (acesso por id) |
| `list()` de ativos | `where("deleted_at", "==", None)` | single-field automático em `deleted_at` |
| unicidade de nome | acesso direto a `prompt_names/{nome}` (documento-guarda, não uma query) | nenhum (acesso por id) |

- **Sem índice composto agora:** o único caso que o exigiria seria `list()` ativos **ordenado por nome** (`(deleted_at ASC, name ASC)` em `firestore.indexes.json`). O contrato não promete ordem, então não usamos `order_by`.
- A ordem de `list()` é **indefinida**: na memória segue a inserção do `dict`; no Firestore, sem `order_by`, segue document id (UUID ⇒ aleatória na prática). Os contract tests comparam por conjunto de ids, não por posição.
- O emulador não exige índice composto (produção sim); como não há composto, isso não afeta o laboratório.

## Opções consideradas

| Critério | Firestore | DynamoDB | Cosmos DB |
|---|---|---|---|
| Modelo de dados | collection/document (JSON até 1 MiB); sem JOIN; modelagem por consulta | table/item; vários itens por partição (itens com a mesma partition key coexistem quando as sort keys diferem); modelagem por access patterns | container/item (JSON); particionado por partition key |
| Chave/partição | document id + collection group; o próprio id é a chave | `PartitionKey` obrigatória + `SortKey` opcional | `PartitionKey` obrigatória; `UniqueKeys` adicionais |
| Unicidade de campo | **não tem `UNIQUE`** ⇒ documento-guarda; a transação lê o guard, verifica o proprietário e usa `transaction.set()` | `ConditionExpression` (`attribute_not_exists`) | **unique keys nativo** (diferencial), mas impostos somente dentro da mesma partição lógica: prompts distribuídos por ID em partições distintas podem repetir nome |
| Consistência | forte por documento; queries eventuais (forte em transações) | eventual; leitura forte opcional; `TransactWriteItems` serializável | 5 níveis configuráveis por request |
| Transações | serializáveis; podem ser re-executadas (função idempotente, sem side effect) | `TransactWriteItems` (até 100 ações) | multi-item, snapshot isolation |
| Custo de leitura | **por documento lido/escrito** ⇒ `list()` sem limite é risco; leitura por id é 1 unidade | por RCU/WCU (provisionado ou on-demand); `Scan` cobra a mesa inteira | por RU/s; query entre partições custa mais |
| Emulação local | Firestore Emulator (Java/Firebase CLI/Docker) | DynamoDB Local (Docker/JAR) | Cosmos Emulator (Linux) |
| SDK | `google-cloud-firestore` (sync `Client` / async `AsyncClient`) | `boto3` | `azure-cosmos` |
| Status | **trilha principal** | ponte conceitual | ponte conceitual |

## Consequências

- O contract test já parametrizado por factory poderá receber uma factory do Firestore na Semana 3 sem alterar os testes de contrato.
- `Prompt.id` é `UUID`; o repositório real converte para document id (`str(id)`).
- **A unicidade de nome é invariante de persistência**, imposta por `save` e `delete` transacionais com documento-guarda em `prompt_names/{nome}` (conteúdo `{prompt_id}`). Presença do guard ⇔ nome em uso por um ativo. `create` do `PromptService` deixou de fazer `list()` + comparação e apenas gera `uuid4()` e delega ao repositório.
- **Ciclo de vida do guard:** `save` reivindica o nome (falha com `DuplicatePromptNameError` se tomado por outro id); no rename, libera o guard do nome antigo; `delete` (soft) remove o guard; `save` que ressuscita reivindica de novo (falha se o nome foi tomado enquanto apagado). Nome com `/` é rejeitado no modelo `Prompt` para não quebrar o path do documento.
- **`Aborted` e idempotência:** `@firestore.transactional` reexecuta a transação em conflito (até 5 tentativas); `uuid4()` é gerado fora da transação e o corpo só lê/escreve Firestore, logo reexecuções são idempotentes. `Aborted` esgotado é mapeado para `RepositoryUnavailableError` (503). O teste de integração com 8 escritas concorrentes do mesmo nome confirma exatamente 1 vencedor e 7 `DuplicatePromptNameError`.
- `update` (exposto por `PUT /prompts/{id}`) é uma operação distinta de `save`: só atua em prompts ativos (id inexistente ou apagado → `PromptNotFoundError`), impõe a mesma unicidade de nome do guard e faz rename/liberação do nome antigo na mesma transação. `save` permanece responsável por criar e ressuscitar.
- `list()` não promete ordem e não terá `order_by` nem índice composto nesta etapa.
- `FIRESTORE_EMULATOR_HOST` ficará restrito ao ambiente local, sem credenciais reais no repositório.

## Referências

- [ADR-0001](0001-llm-provider.md) — abstração do provedor de LLM.
- [ADR-0002](0002-dynamic-extraction.md) — extração dinâmica de campos.
- `docs/plano-estudos.md`, Semana 3 — Firestore e Emulator.
