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

Exige uma chave pessoal no ambiente. `.env.example` é apenas referência de nomes e valores fictícios; o projeto não carrega `.env` automaticamente.

```sh
export GOOGLE_API_KEY="sua-chave-pessoal"
export GEMINI_MODEL="gemini-3.6-flash"
uv run python -m ai_agent_platform.demo
```

## Subindo a API

O provedor é escolhido no composition root: com `GOOGLE_API_KEY` definida, `serve.py` usa `GeminiProvider`; sem ela, usa `FakeLLMProvider`.

```sh
uv run python -m ai_agent_platform.serve
```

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

Com campos dinâmicos, o cliente informa o texto e os campos que deseja extrair:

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

Tipos permitidos em `fields`: `string`, `int`, `float`, `bool` e `date` (formato `AAAA-MM-DD`). Limites: de 1 a 3 campos; nomes devem ser identificadores públicos válidos do Python (até 64 caracteres, não palavras reservadas, não iniciando com `_` nem com `model_`). `fields` é opcional — sem ele, o endpoint usa o contrato fixo de ticket:

```json
{ "text": "Cliente reporta falha no login, urgente." }
```

Response (`200`):

```json
{
  "title": "Falha no login",
  "priority": "alta",
  "deadline": "2026-12-10",
  "tags": ["login"]
}
```

### `POST /classify`

Request:

```json
{ "text": "Meu app não abre", "labels": ["bug", "pergunta", "reclamacao"] }
```

Response (`200`):

```json
{ "label": "bug" }
```

## Tabela de erros

| Status | `type` | Causa |
|---:|---|---|
| 422 | (FastAPI/Pydantic) | Entrada inválida: vazia, só espaços, texto acima de 4000 caracteres, `labels` vazio/acima de 10/com mais de 64 caracteres, `fields` inválido (tipo, nome, quantidade) |
| 429 | `rate_limit` | Rate limit do provedor (esgotado após retry) |
| 502 | `authentication` | Falha de autenticação com o provedor |
| 502 | `provider_error` | Erro não classificado do provedor (inclusive resposta vazia) |
| 502 | `contract_error` | Structured output não atende ao contrato |
| 503 | `unavailable` | Provedor indisponível (5xx) |
| 504 | `timeout` | Tempo limite da requisição excedido |

Corpo de erro (provider/contrato):

```json
{ "error": { "type": "rate_limit", "message": "Limite de requisições do provedor excedido." } }
```

Nenhum corpo de erro expõe prompt, texto enviado, saída do modelo ou `GOOGLE_API_KEY`. Isso vale também para erros 422 de validação: o handler remove o campo `input` que o FastAPI incluiria por padrão e limita `loc` a um nome de campo permitido pelo schema (fallback vazio), sem devolver a fonte da request nem chaves enviadas pelo cliente.

## Retry e timeout

- Timeout síncrono de **30s**, configurável via `HttpOptions` no `GeminiProvider`, cobrindo os backends `httpx` e `httpx2`.
- Retry **somente** para falhas transitórias (429/5xx): até 3 tentativas, backoff exponencial (1s, 2s), com `sleep` injetável nos testes.
- Timeout e falhas de autenticação **não** entram no retry.

## Limitações conhecidas

- Sem correlation ID (adiado para a Semana 7 — observabilidade distribuída).
- Sem cancelamento cooperativo: o timeout cobre o caso síncrono; o cancelamento de tarefa assíncrona fica para a Semana 2+.
- Structured output ainda é JSON no prompt + validação Pydantic após o fato; o `response_schema` nativo do SDK não está aplicado.
- Extração dinâmica aceita apenas os tipos escalares listados acima, no máximo 3 campos; listas e objetos aninhados ficam de fora.
- Provedor real **não validado**: `GOOGLE_API_KEY` não definida e o modelo gratuito da conta segue sem confirmação. Tudo foi testado offline com fakes.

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
