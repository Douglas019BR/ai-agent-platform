# ai-agent-platform

Laboratório pessoal de estudos de Engenharia de IA.

Integração tipada com LLM: API FastAPI + Pydantic, provedor desacoplado por `Protocol` (`LLMProvider`), fake determinístico offline e provedor real Gemini via `google-genai`.

## Pré-requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

```sh
uv sync
```

## Executando offline (sem chave, sem rede)

O modo offline usa `FakeLLMProvider`, determinístico e sem chamada de rede. Para ver os três endpoints e dois erros controlados em ação:

```sh
uv run python -m ai_agent_platform.demo_offline
```

## Executando com o provedor real (Gemini)

Exige uma chave pessoal no ambiente. Ao inicializar a API, `Settings` carrega `.env` automaticamente quando presente; o comando `demo` abaixo lê `GEMINI_MODEL` de `os.environ` e não carrega `.env`. `.env.example` é apenas referência de nomes e valores fictícios.

```sh
export GOOGLE_API_KEY="sua-chave-pessoal"
export GEMINI_MODEL="gemini-3.6-flash"
uv run python -m ai_agent_platform.demo
```

## Subindo a API

O composition root (`container.py`) monta tudo a partir de `Settings` (`.env` ou variáveis de ambiente):

- `LLM_PROVIDER=gemini` + `GOOGLE_API_KEY` → `GeminiProvider`; senão `FakeLLMProvider`.
- `FIRESTORE_EMULATOR_HOST` definido → `FirestorePromptRepository` no emulador (`GOOGLE_CLOUD_PROJECT` deve começar com `demo-`); senão `InMemoryPromptRepository`.

```sh
uv run python -m ai_agent_platform.serve
```

Sem configuração, sobe em modo seguro (`fake` + memória). Para persistir no emulador, suba o Docker Compose e defina `FIRESTORE_EMULATOR_HOST=127.0.0.1:8080` com `GOOGLE_CLOUD_PROJECT=demo-ai-agent-platform` (o código recusa qualquer projeto não-`demo-*` e nunca lê credenciais de nuvem).

## Endpoints

### `POST /chat`

Request:

```json
{ "message": "Explique o que é RAG." }
```

Response (`200`):

```json
{ "response": "RAG é uma arquitetura..." }
```

### `POST /extract`

O cliente informa o texto e os campos que deseja extrair (`fields` é obrigatório):

```json
{
  "text": "João tem 32 anos e trabalha com TI, sua mulher tem 59 e 3 filhas...",
  "fields": { "nome": "string", "idade": "int", "profissao": "string" }
}
```

Response (`200`):

```json
{ "nome": "João", "idade": 32, "profissao": "TI" }
```

Tipos permitidos em `fields`: `string`, `int`, `float`, `bool` e `date` (somente `AAAA-MM-DD`; números Unix são rejeitados). Limites: de 1 a 3 campos; nomes devem ser identificadores públicos válidos do Python (até 64 caracteres, não palavras reservadas, não iniciando com `_` nem com `model_`).

### `POST /classify`

Request:

```json
{ "text": "Meu app não abre", "labels": ["bug", "pergunta", "reclamacao"] }
```

Response (`200`):

```json
{ "label": "bug" }
```

### `/prompts`

- `POST /prompts` → `201` com `{ "id", "name", "content", "deleted_at" }`.
- `GET /prompts` → `200` com a lista de prompts ativos.
- `GET /prompts/{id}` → `200`; um prompt apagado continua visível com `deleted_at` preenchido.
- `PUT /prompts/{id}` → `200` com `{ "id", "name", "content", "deleted_at" }`; só altera prompts ativos (inexistente ou apagado → `404`, nome tomado por outro → `409`).
- `DELETE /prompts/{id}` → `204` (soft delete; some da lista).

Por padrão o `create_app` usa `InMemoryPromptRepository` (dados perdidos ao reiniciar). O `FirestorePromptRepository` já existe e é validado via testes de integração com o emulador, mas ainda não é o repositório padrão da aplicação.

## Tabela de erros

| Status | `type` | Causa |
|---:|---|---|
| 404 | `prompt_not_found` | Prompt inexistente |
| 409 | `duplicate_prompt_name` | Já existe um prompt ativo com esse nome |
| 422 | (FastAPI/Pydantic) | Entrada inválida: vazia, só espaços, texto acima de 4000 caracteres, `labels` vazio/acima de 10/com mais de 64 caracteres, `fields` inválido (tipo, nome, quantidade), UUID de prompt inválido |
| 429 | `rate_limit` | Rate limit do provedor (esgotado após retry) |
| 502 | `authentication` | Falha de autenticação com o provedor |
| 502 | `provider_error` | Erro não classificado do provedor (inclusive resposta vazia) |
| 502 | `contract_error` | Structured output não atende ao contrato |
| 502 | `repository_error` / `repository_permission` | Falha genérica ou permissão negada no armazenamento de prompts |
| 503 | `unavailable` | Provedor indisponível (5xx) |
| 503 | `repository_unavailable` | Armazenamento de prompts indisponível |
| 504 | `timeout` | Tempo limite da requisição excedido |
| 504 | `repository_timeout` | Tempo limite no armazenamento de prompts |

Corpo de erro (provider/contrato):

```json
{ "error": { "type": "rate_limit", "message": "Limite de requisições do provedor excedido." } }
```

Nenhum corpo de erro expõe prompt, texto enviado, saída do modelo ou `GOOGLE_API_KEY`. Isso vale também para erros 422 de validação: o handler remove o campo `input` que o FastAPI incluiria por padrão e limita `loc` a um nome de campo permitido pelo schema (fallback vazio), sem devolver a fonte da request nem chaves enviadas pelo cliente.

## Retry e timeout

- Timeout síncrono de **30s**, configurável via `HttpOptions` no `GeminiProvider`.
- O `google-genai` 3.7.0 pode usar `httpx` ou `httpx2` como backend HTTP (são hierarquias de exceção distintas); por isso os dois timeouts são capturados.
- Retry **somente** para falhas transitórias (429/5xx): 1 a 10 tentativas (padrão 3), `backoff_seconds` entre 0 e 60 (padrão 1), com `sleep` e `jitter` injetáveis. O padrão de jitter é identidade para manter os testes determinísticos; em produção, injete full jitter no composition root.
- Timeout e falhas de autenticação **não** entram no retry: uma chamada que expirou pode ter sido processada no servidor, e repetir duplicaria custo/latência.
- Configuração inválida (`max_attempts < 1`, `backoff_seconds` negativo/não finito, `timeout_ms < 1`, ou acima dos tetos) levanta `ProviderConfigurationError` no startup, antes do app FastAPI existir.
- Pior caso estimado de latência: `tentativas × timeout + Σ backoff` = `3 × 30s + 1s + 2s ≈ 93s`. Não há deadline total ainda — limite externo deve ser aplicado pelo ingress/seu cliente.
- O `Client` do SDK vive enquanto o app vive (construído no `build_app()`); não é fechado por requisição.

## Limitações conhecidas

- Sem correlation ID (adiado para a Semana 7 — observabilidade distribuída).
- Sem cancelamento cooperativo: o timeout cobre o caso síncrono; o cancelamento de tarefa assíncrona fica para a Semana 2+.
- Structured output usa `generate_structured` com `response_schema` nativo no `GeminiProvider`. O schema enviado ao Gemini não usa `extra="forbid"` (a API Developer rejeita `additionalProperties`); chaves extras vindas do modelo são ignoradas, enquanto campos obrigatórios, tipos e datas continuam validados por `parse_structured`. O caminho real está sendo validado com chave pessoal. `/chat` continua textual.
- Extração dinâmica aceita apenas os tipos escalares listados acima, no máximo 3 campos; listas e objetos aninhados ficam de fora.
- Provedor Gemini validado com chave pessoal e `gemini-3.5-flash-lite`; `/chat`, `/extract` e `/classify` responderam em chamada real. Armazenamento de prompts ainda é **somente em memória** por padrão (os dados somem ao reiniciar); o `FirestorePromptRepository` já existe e é exercitado via testes de integração com o emulador, mas ainda não é o repositório padrão do `create_app`.

## Testes

```sh
uv run pytest -q
uv run ruff format --check src tests scripts
uv run ruff check src tests scripts
uv run mypy
uv run python scripts/secret_scan.py
```

O workflow `.github/workflows/ci.yml` executa exatamente esses comandos e falha se o scan de segredos encontrar um padrão proibido.

Nenhum teste faz chamada real ao provedor.

### Testes de integração (Firestore Emulator)

```sh
docker-compose -f docker-compose.yaml up -d
FIRESTORE_EMULATOR_HOST=127.0.0.1:8080 GOOGLE_CLOUD_PROJECT=demo-ai-agent-platform \
  uv run pytest -m integration -o addopts="" -q
docker-compose -f docker-compose.yaml down
```

Os testes de integração são desselecionados do `pytest -q` padrão (o CI não tem emulador). O código recusa subir sem `FIRESTORE_EMULATOR_HOST` e sem project id `demo-*`, impedindo contato com o Firestore real. Nenhuma credencial de nuvem é necessária.
