# Semana 2: Arquitetura, contratos e decisões de engenharia de IA

> Projeto pessoal `ai-agent-platform` | Material de estudo complementar ao `plano-estudos.md` | Meta: 5 sessões de até 90 minutos, podendo concluir antes.
>
> Baseado nos trechos de código e nas decisões discutidas. **Não** representa uma revisão completa do repositório: antes de alterar comportamentos, conferir os testes existentes e preservar contratos intencionais.

## Contexto

A Semana 1 já implementou `/chat`, `/classify`, `/extract`, `LLMProvider` via `Protocol`, `GeminiProvider`, `FakeLLMProvider`, DI via `create_app(provider)` e `Depends`, tratamento de exceções e testes. **Não reimplementar DI ou Service Layer apenas por formalidade.** Priorizar confiabilidade, contratos e testes.

Capacidades técnicas (geração textual, estruturada, streaming, embeddings, tool calling) **não são casos de uso**; classificação e extração são casos de uso. Toda abstração adicional precisa de justificativa concreta.

## Como usar

Para cada questão: ler a análise, registrar a decisão em `notes/` ou em um ADR curto, implementar apenas a mudança justificada e executar os testes existentes. As duas primeiras questões foram discutidas em conjunto; as demais são recomendações para experimentar e depois debater.

## Critérios de aceite

- [ ] Manter os três endpoints e os contratos HTTP intencionais.
- [ ] Serviços dependem de contratos, não de SDKs ou FastAPI; não importam `google.genai` nem `GeminiProvider`.
- [ ] Adaptadores traduzem erros do SDK em erros da aplicação, separando falha de infraestrutura de falha de contrato.
- [ ] Testes unitários e de API rodam offline, sem rede nem credenciais.
- [ ] Definir claramente as regras de extração, classificação e geração estruturada.
- [ ] Extração aceita `null` para informação ausente sem permitir chaves omitidas.
- [ ] Labels são comparados sem distinção de capitalização, com rejeição de ambiguidades.
- [ ] Política de retry está documentada e testada.
- [ ] Cada abstração adicional tem justificativa concreta.
- [ ] Executar a suíte completa após cada etapa; documentar decisões e trade-offs no diário técnico.

---

## Dia 1 — Contratos de extração e JSON Schema

### Problema observado

`parse_extraction` cria campos com `(_TYPE_MAP[field_type], ...)`. O campo é obrigatório e **não aceita `null`** quando o tipo é `int`, `str`, etc. A especificação acordada prevê chave obrigatória com valor nulo se a informação não estiver presente.

### O que um JSON Schema garante (quando validado corretamente)

- Estrutura de objeto, campos obrigatórios e tipos declarados.
- Restrições como enums, comprimentos, intervalos e formatos, conforme schema/validador.
- Proibição de chaves extras quando configurada (`extra='forbid'`).
- Rejeição de resposta incompatível, inclusive com `ContractError` controlado.

### O que ele **não** garante

- Verdade factual: `{"age": 45}` pode ter tipo correto e valor inventado.
- Relevância ou qualidade semântica da classificação.
- Ausência de prompt injection no texto de entrada.
- Que o modelo sempre conseguirá gerar uma resposta válida.
- Que coerções automáticas não ocorrerão: o Pydantic pode converter certos valores sem `strict=True`.
- Que toda regra de negócio esteja representada no schema.

Com schemas dinâmicos, documentar a limitação de OpenAPI: `response_model=None` não expressa o schema específico de cada requisição. Um envelope estável como `{"data": {...}}` é uma opção, não uma exigência desta semana.

### Tarefas

- [ ] Alterar o modelo dinâmico para aceitar `None` com chave obrigatória: `(_TYPE_MAP[field_type] | None, ...)`.
- [ ] Ajustar o prompt para exigir todas as chaves e `null` para dados ausentes, sem inventar valores.
- [ ] Testar campos ausentes, chave omitida, chave extra, tipos errados e JSON inválido.
- [ ] Decidir explicitamente entre coerção e validação estrita do Pydantic. Avaliar `ConfigDict(extra="forbid", strict=True)` e particularidades de datas em JSON.
- [ ] Rever validação de nomes de campos e labels, inclusive caracteres especiais e duplicatas.
- [ ] Conferir `structured.py` no arquivo real: a versão colada na conversa parece ter sofrido corrupção de formatação; não presumir erro de sintaxe sem verificar.
- [ ] Testar `strict=True` e datas, observando diferenças entre validação de objetos Python e JSON.
- [ ] Criar um exemplo estruturalmente válido e semanticamente errado; registrar por que o schema não o detecta.

**Aceite:** valores ausentes são `null`; campos obrigatórios não podem desaparecer; dados inválidos geram `ContractError` controlado.

---

## Dia 2 — Service Layer e fronteira entre camadas

### Situação observada

Os endpoints constroem prompts, chamam o provider e interpretam respostas diretamente. A DI já está bem encaminhada por `create_app(provider)` e `Depends(get_provider)`.

### Regra prática de responsabilidades

| Camada | Responsabilidade | Não deve conhecer |
|---|---|---|
| **Endpoint / API** | HTTP, request/response, DI, status codes, handlers de exceção | Detalhes do SDK e construção do prompt |
| **Service / caso de uso** | Orquestração, prompt do caso de uso, regras semânticas, seleção/normalização de labels | FastAPI, autenticação do SDK, detalhes de rede |
| **Provider concreto** | SDK, modelo, credenciais, timeouts, tradução de erros de infraestrutura | Labels permitidos e regras de classificação |
| **Structured adapter** | Parsing JSON, validação de schema e tradução de falha de formato | Regras de negócio como o significado de um label |

### Decisões de desenho

- Extrair `ClassificationService` e `ExtractionService` para encapsular orquestração e regras da aplicação.
- **Não** criar `ChatService` que apenas delega `return provider.generate(message)`, salvo se houver valor concreto: política de contexto, histórico, seleção de prompt ou regras de segurança. Registrar a decisão.
- Injetar `LLMProvider` nos services, sem instanciar SDKs ali.
- Manter endpoints responsáveis por HTTP, schemas e status codes; preservar `create_app(provider)` como composition root simples.

Exemplo conceitual (requer o contrato estruturado descrito no Dia 3):

```python
class ClassificationService:
    def __init__(self, provider: StructuredGenerationProvider):
        self.provider = provider

    def classify(self, text: str, labels: list[str]) -> str:
        prompt = build_classify_prompt(text, labels)
        result = self.provider.generate_structured(prompt, ClassifyResponse)
        return normalize_label(result.label, labels)
```

### Normalização de labels (decisão discutida)

Se o usuário informou `Positive` e o modelo retornou `positive`, aceitar a correspondência sem nova chamada ao LLM e **devolver o label exatamente como foi informado**. Usar `casefold()` para comparar; rejeitar listas ambíguas como `['Positive', 'positive']` e rejeitar correspondências semânticas aproximadas ou traduções automáticas. Definir separadamente se espaços nas extremidades serão tolerados. Validar duplicatas equivalentes também na entrada, para evitar ambiguidade antes de chamar o modelo.

```python
def normalize_label(predicted: str, allowed: list[str]) -> str:
    matches = [x for x in allowed if x.casefold() == predicted.casefold()]
    if len(matches) != 1:
        raise ContractError("Label inválido ou ambíguo")
    return matches[0]
```

### Tarefas

- [ ] Extrair orquestração de `/classify` e `/extract` para services; manter as funções puras `build_classify_prompt` e `build_extract_prompt`.
- [ ] Decidir e justificar a existência ou ausência de `ChatService`.
- [ ] Testar services com `FakeLLMProvider` e rotas com provider injetado, sem FastAPI nos services.
- [ ] Normalizar capitalização preservando o label original do consumidor e rejeitar ambiguidades.
- [ ] Garantir que services não importam classes do SDK Gemini.

**Aceite:** nenhum service importa o SDK Google; testes de services rodam offline; endpoints permanecem compatíveis.

### Uma limitação essencial

JSON válido + label permitido **não garante classificação semanticamente correta**. Qualidade de classificação deve ser medida com datasets e avaliações (Semana 5); validação em tempo real pode ajudar em casos críticos, mas custa latência e chamadas adicionais. Não acrescentar um segundo LLM avaliador por padrão.

---

## Dia 3 — Contratos de geração estruturada

### Questão arquitetural

`LLMProvider.generate(prompt: str) -> str` serve para texto livre, mas `/classify` e `/extract` exigem JSON validado. Decidir se basta gerar texto + validar ou se vale introduzir uma capacidade opcional de structured output nativo.

### Alternativas

1. **Somente texto:** `generate()` retorna string; a aplicação faz parsing e validação. Simples e portátil, mas não aproveita necessariamente structured output nativo.
2. **Interface monolítica:** um provider oferece `generate`, `generate_structured`, `embed`, `stream` etc. Pode forçar implementações a expor operações que não suportam. Evitar neste estágio.
3. **Interfaces segregadas:** um contrato textual e outro estruturado; implementações concretas podem suportar um ou ambos.

```python
from typing import Protocol, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

class TextGenerationProvider(Protocol):
    def generate(self, prompt: str) -> str: ...

class StructuredGenerationProvider(Protocol):
    def generate_structured(self, prompt: str, schema: type[T]) -> T: ...
```

### Decisão discutida

Experimentar **capacidades segregadas apenas para texto e saída estruturada**, sem introduzir embeddings, streaming ou agentes agora. Um adapter pode implementar `StructuredGenerationProvider` sobre um provider textual, realizando parsing e validação. Isso é um fallback, **não** equivale às garantias de geração estruturada nativa.

### JSON bruto ou objeto Pydantic?

Você sugeriu retornar JSON bruto e validar depois. Essa escolha é defensável e mantém o provider simples. A preferência registrada é: o **adapter estruturado** retorna objeto Pydantic validado estruturalmente; o **service** verifica as regras semânticas. Isso evita duplicação de parsing em vários services e não obriga o SDK concreto a conhecer regras de negócio. Não é necessário armazenar a resposta bruta; se for retida para diagnóstico, aplicar controles de privacidade.

### Tarefas

- [ ] Comparar `generate()` textual + `parse_structured()` versus geração estruturada nativa do provider.
- [ ] Se houver benefício demonstrável, propor contrato adicional sem obrigar todos os providers a suportá-lo.
- [ ] Evitar vazar objetos específicos do Gemini para os services.
- [ ] Definir comportamento quando o provider não oferece structured output nativo.
- [ ] Testar equivalência de contratos e erros de saída malformada, inclusive resposta incompleta.
- [ ] Documentar por que a opção escolhida é adequada ao escopo atual e por que outras capacidades não foram adicionadas.

**Aceite:** decisão justificada; validação continua sob controle da aplicação, mesmo com schema fornecido ao modelo.

---

## Dia 4 — Resiliência, configuração e concorrência

### Pontos identificados em `GeminiProvider`

- `max_attempts` não é validado: zero tentativas produz mensagem enganosa.
- `backoff_seconds` e `timeout_ms` devem ter limites válidos.
- Retry cobre 429 e indisponibilidade, mas não timeout; isso pode ser uma decisão correta, desde que explícita.
- Backoff exponencial sem jitter pode sincronizar tentativas de múltiplos clientes.
- `_build_client` classifica qualquer falha de construção como erro de autenticação; avaliar `ProviderConfigurationError` e não mascarar bugs.
- `generate` é síncrono; rotas `def` do FastAPI são apropriadas para operações bloqueantes, enquanto `async def` chamando código síncrono pode bloquear o event loop.
- Injeção de `sleep` facilita testes sem espera real: manter.
- Considerar **deadline total** da operação: três tentativas de 30 segundos podem violar o prazo da API.
- Não repetir operações com efeitos colaterais sem estratégia de idempotência.
- Verificar se `httpx2` é dependência intencional; remover se desnecessária, após verificar o ambiente.
- Confirmar o lifecycle do client e se precisa de fechamento explícito.

### Categorias de falha e retry

| Falha | Retry automático? | Motivo |
|---|---|---|
| HTTP 429 / rate limit | **Talvez** | Respeitar `Retry-After` quando disponível; limite de tentativas e prazo total |
| HTTP 500/502/503/504 | **Talvez** | Pode ser falha temporária; usar backoff e jitter |
| Timeout de rede | **Com cautela** | A primeira chamada pode ter sido processada; custo/latência duplicados |
| HTTP 401/403 | **Não** | Credencial ou permissão precisa ser corrigida |
| HTTP 400 / entrada inválida | **Não** | Repetir a mesma requisição não corrige o contrato |
| JSON/schema inválido | **Não automaticamente** | Nova geração pode ajudar, mas é política de reparo, não retry de transporte |
| Resultado semanticamente errado | **Não automaticamente** | Precisa de avaliação e estratégia de correção, não repetição cega |

### Onde ficam erros e retries

- Provider: converte erros específicos do SDK em exceções da aplicação e aplica política técnica de retry.
- Service: define requisitos e limites do caso de uso, inclusive orçamento total de tempo quando necessário.
- Endpoint: traduz exceções conhecidas para HTTP sem expor credenciais ou detalhes internos.

### Tarefas e exercícios

- [ ] Validar `max_attempts >= 1`, `backoff_seconds >= 0`, `timeout_ms > 0`, com limites operacionais razoáveis.
- [ ] Documentar política de retry, orçamento total e se timeout deve ou não ser repetido.
- [ ] Avaliar jitter com gerador injetável para testes determinísticos.
- [ ] Distinguir erro de configuração de erro de autenticação.
- [ ] Revisar concorrência do FastAPI sem migrar para async sem necessidade.
- [ ] Testar 429 seguido de sucesso e verificar a contagem de tentativas.
- [ ] Testar 401 e confirmar ausência de retry.
- [ ] Testar 503 até esgotar tentativas.
- [ ] Testar timeout e documentar a política.
- [ ] Testar `max_attempts=0` como erro de configuração imediato.
- [ ] Medir a latência máxima estimada incluindo timeouts e backoff.

**Aceite:** configuração inválida falha cedo; testes de retries não esperam tempo real; erros têm categorias coerentes.

---

## Dia 5 — Testes de contrato e revisão final

- [ ] Testar `GeminiProvider` com cliente falso: sucesso, 401/403, 429, 5xx, timeout, resposta vazia e erro inesperado.
- [ ] Testar contagem de tentativas e backoff, inclusive casos sem retry.
- [ ] Testar `/classify`: label permitido, label fora da lista, entrada inválida e conteúdo malicioso como dado.
- [ ] Testar `/extract`: `null`, tipos, chaves faltantes e extras, JSON inválido e dados ambíguos.
- [ ] Testar handlers HTTP e ausência de segredos nas respostas.
- [ ] Rodar lint, type checking e todos os testes; revisar cobertura por comportamento, não apenas porcentagem.
- [ ] Rodar testes sem rede e sem API key.
- [ ] Trocar provider real por fake sem alterar código dos services.
- [ ] Testar regras de normalização e extração com funções puras.
- [ ] Verificar que os testes detectam uma regressão proposital.
- [ ] Registrar mudanças de contrato em `docs/` e atualizar exemplos no README.
- [ ] Remover abstrações que não tragam isolamento, clareza ou substituibilidade reais.

### Testabilidade sem complexidade desnecessária

Já acertado no projeto:

1. `LLMProvider(Protocol)` desacopla contrato de implementação concreta.
2. `create_app(provider)` permite injetar provider falso em testes de API.
3. `client: _Client | None` permite testar o adapter Gemini com client simulado.
4. `sleep: Callable` permite testar backoff sem atrasos reais.
5. `build_classify_prompt` e `build_extract_prompt` como funções puras são fáceis de testar.
6. Exceções próprias evitam que testes e camadas superiores dependam de classes do SDK.

Mudanças com bom custo-benefício:

- Extrair `ClassificationService` e `ExtractionService` quando reduzirem orquestração nos endpoints.
- Testar contratos do provider e parsing com dados determinísticos.
- Introduzir `StructuredGenerationProvider` somente se o ganho de contrato e integração nativa justificar a implementação.
- Adicionar validação de configuração e testes de erro, sem construir um framework de resiliência.

Sinais de overengineering:

- Interfaces para classes com uma única responsabilidade trivial e sem necessidade de substituição.
- Factories e containers de DI complexos para três endpoints.
- `ChatService` sem nenhuma regra além de delegar a chamada.
- Criar suporte a embeddings, streaming, agentes ou múltiplos clouds antes de haver consumidor.
- Mocks que reproduzem detalhes internos do SDK em vez de testar comportamentos observáveis.

**Aceite final:** testes passam offline; provider pode ser substituído; respostas e falhas seguem contratos documentados; não houve refatoração desnecessária.

---

## Ordem de prioridade se terminar em menos de uma semana

1. **Essencial:** `null` na extração, testes de contrato, validação de configuração e separação das regras de negócio.
2. **Importante:** política de retry/erros, validação estrita e análise de concorrência.
3. **Opcional:** jitter, structured output nativo, abstrações adicionais de capabilities.

## Dúvidas a responder no diário técnico

1. O `LLMProvider` deve ser textual ou expressar capacidades distintas?
2. Qual é a fronteira entre provider, service e endpoint?
3. Que falhas são transitórias e quando um retry piora a situação?
4. Quais garantias um schema JSON oferece e quais não oferece?
5. Que alterações melhoraram a testabilidade sem aumentar complexidade desnecessariamente?

## Segurança

Este documento é material de estudo pessoal. Não adicionar código, credenciais, logs, prompts ou informações internas de clientes ou do empregador ao repositório pessoal. Revisar mudanças antes do push.

## Próxima etapa

Quando concluir, compartilhar o resumo das decisões, testes e eventuais trechos alterados para revisão. Depois seguir para **Semana 3: Firestore, Emulator e persistência**, sem antecipar a integração nesta semana.
