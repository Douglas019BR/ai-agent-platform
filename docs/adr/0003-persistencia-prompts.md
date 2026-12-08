# ADR-0003: Persistência de prompts — Firestore como trilha principal

- Status: Aceito (desenho apenas; implementação na Semana 3)
- Data: 2026-12-07
- Decisores: usuário; `deepseek-v4-pro` planejou

## Contexto

A Semana 2 entregou `PromptRepository` (Protocol), `InMemoryPromptRepository`, `PromptService` e as rotas `/prompts` usando apenas memória. Não há persistência real: os dados são perdidos ao reiniciar o processo, conforme registrado no README. O `plano-estudos.md` define GCP/Firestore como trilha principal, com AWS e Azure como mapeamentos conceituais.

## Decisão

Nesta semana o repositório usa **somente** `InMemoryPromptRepository`. A implementação real `FirestorePromptRepository` entra na **Semana 3**, com emulador local. Esta ADR registra apenas o desenho e a comparação; nenhum SDK de nuvem é adicionado agora.

## Opções consideradas

| Critério | Firestore | DynamoDB | Cosmos DB |
|---|---|---|---|
| Modelo de dados | collection/document | table/item | container/item |
| Chave/partição | document ID + collection group | partition key (+ sort key) | partition key |
| Consistência | forte por documento; queries eventuais | eventual (ou forte na leitura) | configurável (5 níveis) |
| Transações | sim (até 500 operações, serializável) | `TransactWriteItems` (limitado) | sim (multi-item) |
| Emulação local | Firestore Emulator | DynamoDB Local | Cosmos Emulator (Linux) |
| SDK | `google-cloud-firestore` | `boto3` | `azure-cosmos` |
| Status | **trilha principal** | ponte conceitual | ponte conceitual |

## Consequências

- O contract test já parametrizado por factory poderá receber uma factory do Firestore na Semana 3 sem alterar os testes.
- `Prompt.id` é `UUID`; o repositório real converterá para document id.
- A checagem de nome duplicado em `PromptService.create` é `check-then-act`; no Firestore deve virar operação transacional para evitar corrida entre requisições concorrentes.
- `FIRESTORE_EMULATOR_HOST` ficará restrito ao ambiente local, sem credenciais reais no repositório.

## Referências

- [ADR-0001](0001-llm-provider.md) — abstração do provedor de LLM.
- [ADR-0002](0002-dynamic-extraction.md) — extração dinâmica de campos.
- `docs/plano-estudos.md`, Semana 3 — Firestore e Emulator.
