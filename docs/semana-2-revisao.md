# Semana 2 — Apontamentos da revisão

> Revisão estática do código e dos documentos da Semana 2 (branch `main`, após o merge do PR #2).
> **Limite da revisão:** `uv` não está instalado no ambiente onde a revisão foi feita, então lint, mypy e pytest **não foram reexecutados**. Os números do diário (174 testes verdes) não foram reconfirmados; rode `uv run pytest -q` localmente antes de abrir a Semana 3.

## Veredito

A semana cumpre os critérios do `plano-estudos.md`: `PromptService` não importa Firestore (garantido por `scripts/check_architecture.py`), a API só traduz HTTP, o contract test é parametrizado por factory e os providers podem ser trocados via `dependency_overrides`. Os apontamentos abaixo são **riscos para a Semana 3**, não defeitos bloqueantes.

## O que está bom (vale entender e repetir)

- **Ports & Adapters real:** `PromptRepository` e as portas de LLM são `Protocol`; os services dependem da porta, nunca do adaptador.
- **Portas segregadas** (`TextGenerationProvider` / `StructuredGenerationProvider`): princípio da segregação de interfaces (ISP) aplicado de verdade.
- **Contract test por factory:** a Semana 3 só precisa adicionar um `pytest.param` com a factory do Firestore.
- **Guardrail determinístico de arquitetura:** o import graph é verificado por AST no CI, não por revisão manual.
- **Decisões registradas em ADR e diário**, inclusive as recusadas (async adiado, `GET` de apagado retorna 200).

## Apontamentos

### Alta prioridade (resolver antes ou no Dia 1 da Semana 3)

1. **`delete` não é idempotente e o contrato não diz isso.**
   `InMemoryPromptRepository.delete` chama `get` e regrava `deleted_at = clock()`. Um segundo `DELETE` retorna 204 e **sobrescreve** o timestamp original. Decidir e testar no contrato: (a) segundo delete mantém o primeiro `deleted_at`; ou (b) segundo delete levanta erro. No Firestore isso vira uma transação de leitura+escrita, então o comportamento precisa estar definido antes.

2. **Unicidade de nome é `check-then-act` (race condition).**
   `PromptService.create` faz `list()` e compara nomes. Com dois requests simultâneos, ambos passam. O Firestore **não tem constraint de unicidade** em campo; a técnica usual é um documento-guarda (ex.: `prompt_names/{nome_normalizado}`) criado na mesma transação do prompt. Isso muda onde a regra mora: provavelmente no repositório (operação atômica), não no service. É a principal decisão de arquitetura da semana → candidato a ADR.

3. **Falhas de infraestrutura ainda não têm tradução.**
   O critério da Semana 2 ("falhas de infra traduzidas para erros da aplicação") só foi cumprido para providers de LLM. Para repositório não existe um `PromptRepositoryError`/`RepositoryUnavailableError`. Ao introduzir `google.api_core.exceptions`, o adapter deve capturá-las e levantar erro de domínio, com handler HTTP (503/504) e sem vazar mensagem bruta do SDK.

4. **Contrato incompleto para o que o Firestore vai exigir.**
   Faltam casos: `save` sobre prompt apagado (ressuscita?), `delete` duplo, e ordenação de `list()` (hoje comparada como conjunto, ok, mas a API pública expõe a ordem de inserção do `dict` sem prometer nada). No Firestore, sem `order_by`, a ordem é por document ID (com UUID, na prática aleatória).

### Média prioridade

5. **Falta `update` (PUT).** `save` é upsert, mas não há caso de uso "renomear/alterar conteúdo" com checagem de unicidade e existência. O Dia 5 da Semana 3 pede `PUT /prompts`. Definir: `PUT` em id inexistente = 404 (não upsert); renomear para nome existente = 409.

6. **`list()` sem limite nem paginação.** Em memória é irrelevante; no Firestore é leitura cobrada por documento. Mesmo sem implementar paginação, registrar a decisão (cursor com `start_after`, limite padrão).

7. **Composition root fixo em memória.** `create_app` usa `InMemoryPromptRepository` por padrão e não há `settings.py` (decisão consciente da Semana 2). Na Semana 3 isso precisa de configuração tipada (ex.: `pydantic-settings`) e de **guard-rail**: recusar subir contra projeto real quando em teste (ver documento de preparação).

8. **`Prompt` sem metadados.** Não há `created_at`/`updated_at`. Não antecipar versionamento (Semana 4), mas decidir no Dia 1 se timestamps de criação/atualização entram agora, porque mudam o schema do documento.

### Baixa prioridade / observações

9. `_SCHEMA_FIELDS` em `main.py` é uma allow-list global de nomes de campo para sanitizar o `loc` do 422. Funciona, mas cresce a cada rota; ao adicionar `PUT` lembrar de revisar. Candidata a refatoração futura, não agora.
10. `get` devolve registro apagado com 200 — decisão sua, documentada. Garanta que o repositório Firestore reproduza isso (documento mantido, não removido).
11. O desenho síncrono continua coerente: `google-cloud-firestore` tem `Client` (sync) e `AsyncClient`. Começar sync mantém a decisão da Semana 2; a migração async fica pendente e já documentada.
12. Dívidas já registradas no diário e ainda abertas: normalização de labels com `casefold`, migração async com deadline/cancelamento, `bool` aceito em `max_attempts`.

## Perguntas para responder no diário antes de implementar

- Qual é a regra para `delete` repetido e para `save` sobre prompt apagado?
- A unicidade de nome é regra de domínio (service) ou invariante de persistência (repositório/transação)?
- Nome duplicado considera apagados? (hoje: não; `list()` só vê ativos.)
- Como o erro de infraestrutura do repositório aparece na API?
