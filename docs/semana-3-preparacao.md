# Semana 3 — Preparação: o que estudar antes de implementar

> Objetivo da semana (`plano-estudos.md`): persistir prompts em Firestore e dominar o ciclo local com emulador.
> Este documento **não** define a implementação (isso vem passo a passo, com decisões suas). Ele lista os tópicos para estudar antes, na ordem sugerida, com perguntas de autoavaliação.
> Escopo: nada de Prompt Registry/versionamento (Semana 4), auth, deploy ou agentes. Apenas dados sintéticos.

## Ordem sugerida (≈ 3–4 sessões de 1h30)

### 1. Modelo de dados do Firestore (prioridade máxima)

- Hierarquia: **collection → document → subcollection**; documento ≈ JSON com limite de 1 MiB; não há JOIN.
- **Document ID**: gerado automaticamente vs definido por você. Aqui o `Prompt.id` é `UUID` → `str(uuid)` como document id (leitura por ID é a operação mais barata).
- **Consultas**: igualdade, desigualdade, `in`, `array-contains`; consultas são sobre **uma coleção**; o resultado é ordenado por ID se não houver `order_by`.
- **Índices**: single-field automáticos; **compostos** exigem criação explícita (arquivo `firestore.indexes.json`). Consulta com filtro de igualdade + `order_by` em outro campo exige composto.
- **Modelagem por consulta**: desenhe a partir de "quais leituras preciso", não de normalização relacional.
- Cobrança: por documento lido/escrito → por que `list()` sem limite é um risco de custo.

*Autoavaliação:* como listar só prompts ativos (`deleted_at == null`) ordenados por nome? Que índice isso exige?

### 2. Consistência, transações e concorrência (núcleo da semana)

- **Transações** (leituras antes das escritas; podem ser **re-executadas** → função da transação deve ser idempotente/sem efeitos colaterais) vs **batched writes** (só escrita, atômico).
- Controle de concorrência: é uma configuração do banco. As bibliotecas de servidor (Python incluso) seguem essa configuração: **pessimista** por padrão na edição Standard, **otimista** na Enterprise. Os SDKs mobile/web são sempre otimistas.
- **Unicidade**: o Firestore não tem `UNIQUE`. Padrões: documento-guarda com ID = valor único; `create()` (falha se já existe) vs `set()`/upsert.
- **Idempotência**: operação repetida produz o mesmo estado (ligada ao `delete` duplo apontado na revisão da Semana 2).
- Limites atuais: requisição de até 18 MiB e transação de até 270 s (60 s ociosa). A página de cotas não lista mais o limite de 500 operações citado no ADR-0003; o 500 que resta é de *field transformations* por documento.

*Autoavaliação:* dois `POST /prompts` simultâneos com o mesmo nome — descreva passo a passo como a transação garante que só um vence.

### 3. Google Cloud Client Libraries e ADC

- Pacote `google-cloud-firestore`: `Client` (sync) vs `AsyncClient`. Manter **sync** (coerente com a decisão da Semana 2).
- **Application Default Credentials (ADC)**: ordem de busca (variável `GOOGLE_APPLICATION_CREDENTIALS` → `gcloud auth application-default login` → metadata server). Entender por que **nunca** criar chave JSON de service account para este laboratório.
- **Service account** vs conta de usuário; princípio do menor privilégio (`roles/datastore.user`).
- Exceções: `google.api_core.exceptions` (`NotFound`, `AlreadyExists`, `ServiceUnavailable`, `DeadlineExceeded`, `Aborted`, `PermissionDenied`) → mapear para erros de domínio.
- Retry/timeouts padrão do SDK vs os seus (compare com a política do `GeminiProvider`).

*Autoavaliação:* o que acontece se `FIRESTORE_EMULATOR_HOST` não estiver definido e o teste rodar? Como impedir que escreva no projeto real?

### 4. Firestore Emulator e isolamento de testes

- Como o SDK detecta o emulador (`FIRESTORE_EMULATOR_HOST`), project id fictício (convenção `demo-*`) e por que isso evita contato com projeto real.
- Subir o emulador: Firebase CLI (`firebase emulators:start`) ou imagem Docker/gcloud; requer **Java**. Escolher **script vs docker compose** (decisão sua, Dia 3).
- Endpoint de limpeza do emulador (`DELETE /emulator/v1/projects/{id}/databases/(default)/documents`) vs coleção com prefixo único por teste.
- **Diferenças emulador × serviço real:** índices compostos não são exigidos no emulador (mas são em produção), latência, regras de segurança, cotas, consistência. Isso é o "calcanhar de Aquiles" do teste local.
- Marcar testes de integração (`pytest.mark.integration`) e mantê-los **fora** do `pytest -q` padrão, ou condicionados a variável/serviço — o CI atual não tem emulador.

*Autoavaliação:* como garantir no código que testes falham se o host do emulador não estiver setado?

### 5. Padrões de arquitetura que reaparecem

- **Contract tests** com duas factories (memória e Firestore): o que muda na fixture (setup/teardown de estado).
- **Tradução de erros na fronteira** (adapter → erro de domínio → handler HTTP).
- **Composition root com configuração tipada** (`pydantic-settings`): seleção do repositório por configuração, falhando cedo.
- **Unit of Work** (conceito): só para saber o nome; Firestore transaction cobre o caso aqui.

### 6. Ponte multicloud (entrega no ADR)

Preencher a tabela do ADR-0003 com mais profundidade: particionamento, consistência, transações e emulação local em **Firestore × DynamoDB × Cosmos DB**. Pontos para pesquisar: `ConditionExpression` do DynamoDB (equivale ao documento-guarda para unicidade), `TransactWriteItems`, partition key de Cosmos e custo em RU/s.

## Leituras recomendadas (fontes oficiais)

- Firestore: *Data model*, *Queries*, *Index overview*, *Transactions and batched writes*, *Emulator Suite*.
- Python client: `google-cloud-firestore` (docs de transações e `create()`).
- Auth: *Application Default Credentials* e *Authenticate for using client libraries*.
- Confirme limites e comportamentos na documentação **atual** — valores mudam.

## Decisões que você terá de tomar (proposta de pauta, uma por vez)

1. Semântica de `delete` duplo e `save` sobre apagado (contrato).
2. Onde mora a unicidade de nome (service vs repositório transacional) e uso de documento-guarda.
3. Metadados (`created_at`/`updated_at`) entram agora?
4. Emulador: script local ou docker compose; como separar testes de integração no CI.
5. Configuração tipada: introduzir `pydantic-settings` agora? Como bloquear projeto real.
6. Erro de infraestrutura do repositório: nome, status HTTP.

## Pré-requisitos práticos para verificar

- [ ] `uv`, Java e Firebase CLI (ou Docker) disponíveis na máquina.
- [ ] `uv run pytest -q` verde na `main` antes de começar.
- [ ] Nenhuma credencial real configurada (`gcloud auth list`, `GOOGLE_APPLICATION_CREDENTIALS` vazio).

## Próximo passo proposto

Quando você terminar os tópicos 1 e 2, abrimos o **Passo 0 da Semana 3**: fechar o contrato do repositório (itens 1 e 4 da revisão) ainda só com memória, antes de tocar no Firestore.
