# Semana 2: Perguntas arquiteturais e decisões de engenharia de IA

> Material complementar ao plano de refatoração da Semana 2 do projeto pessoal `ai-agent-platform`. Baseado nos trechos de código compartilhados e nas discussões realizadas. Não representa uma revisão completa do repositório.

## Como usar

Para cada questão: leia a análise, registre sua decisão em `notes/` ou em um ADR curto, implemente apenas a mudança justificada e execute os testes existentes. As duas primeiras questões foram discutidas em conjunto; as questões 3 a 5 são recomendações para você experimentar e depois debatermos.

---

## 1. O `LLMProvider` deve ser textual ou expressar capacidades distintas?

### Situação atual

```python
class LLMProvider(Protocol):
    def generate(self, prompt: str) -> str: ...
```

Essa interface é suficiente para geração livre de texto, mas `/classify` e `/extract` precisam de respostas estruturadas. **Capacidades técnicas não são casos de uso:** geração textual, geração estruturada, streaming, embeddings e tool calling são capacidades; classificação e extração são casos de uso.

### Alternativas

1. **Somente texto:** `generate()` retorna string; a aplicação faz parsing e validação. Simples, portátil, mas não aproveita necessariamente structured output nativo.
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

Você sugeriu retornar JSON bruto e validar depois. Essa escolha é defensável e mantém o provider simples. Minha preferência é: o **adapter estruturado** retorna objeto Pydantic validado estruturalmente; o **service** verifica as regras semânticas. Isso evita duplicação de parsing em vários services e não obriga o SDK concreto a conhecer regras de negócio. Não é necessário armazenar a resposta bruta; se for retida para diagnóstico, aplicar controles de privacidade.

### Normalização de labels (decisão discutida)

Se o usuário informou `Positive` e o modelo retornou `positive`, aceitar a correspondência sem nova chamada ao LLM e **devolver o label exatamente como foi informado**. Usar `casefold()` para comparar; rejeitar listas ambíguas como `['Positive', 'positive']` e rejeitar correspondências semânticas aproximadas ou traduções automáticas. Definir separadamente se espaços nas extremidades serão tolerados.

```python
def normalize_label(predicted: str, allowed: list[str]) -> str:
    matches = [x for x in allowed if x.casefold() == predicted.casefold()]
    if len(matches) != 1:
        raise ContractError("Label inválido ou ambíguo")
    return matches[0]
```

**Atenção:** validar duplicatas equivalentes também na entrada para evitar ambiguidade antes de chamar o modelo.

### Checklist

- [ ] Escolher explicitamente contrato textual, estruturado ou ambos.
- [ ] Garantir que services não importam classes do SDK Gemini.
- [ ] Testar fallback textual com JSON válido, inválido e resposta incompleta.
- [ ] Normalizar capitalização preservando o label original do consumidor.
- [ ] Rejeitar labels ambíguos após normalização.
- [ ] Registrar por que não adicionou outras capacidades agora.

---

## 2. Qual é a fronteira entre provider, service e endpoint?

### Regra prática

| Camada | Responsabilidade | Não deve conhecer |
|---|---|---|
| **Endpoint / API** | HTTP, request/response, DI, status codes, handlers de exceção | Detalhes do SDK e construção do prompt |
| **Service / caso de uso** | Orquestração, prompt do caso de uso, regras semânticas, seleção/normalização de labels | FastAPI, autenticação do SDK, detalhes de rede |
| **Provider concreto** | SDK, modelo, credenciais, timeouts, tradução de erros de infraestrutura | Labels permitidos e regras de classificação |
| **Structured adapter** | Parsing JSON, validação de schema e tradução de falha de formato | Regras de negócio como significado de um label |

### Aplicação ao código atual

Seu endpoint `/classify` constrói o prompt, chama `llm.generate` e interpreta a resposta. A refatoração sugerida é mover essa orquestração para `ClassificationService`, mantendo a função pura `build_classify_prompt` e o endpoint restrito ao HTTP.

```python
class ClassificationService:
    def __init__(self, provider: StructuredGenerationProvider):
        self.provider = provider

    def classify(self, text: str, labels: list[str]) -> str:
        prompt = build_classify_prompt(text, labels)
        result = self.provider.generate_structured(prompt, ClassifyResponse)
        return normalize_label(result.label, labels)
```

Este exemplo é **conceitual**: requer implementar o contrato estruturado e importar os componentes correspondentes.

### E o `/chat`?

Não criar um `ChatService` que apenas delega uma chamada, salvo se houver valor concreto (política de contexto, histórico, seleção de prompt, regras de segurança). Evitar camadas cerimoniais.

### Onde ficam erros e retries?

- Provider: converte erros específicos do SDK em exceções da aplicação e aplica política técnica de retry.
- Service: define requisitos e limites do caso de uso, inclusive orçamento total de tempo quando necessário.
- Endpoint: traduz exceções conhecidas para HTTP sem expor credenciais ou detalhes internos.

### Uma limitação essencial

JSON válido + label permitido **não garante classificação semanticamente correta**. Qualidade de classificação deve ser medida com datasets e avaliações (Semana 5); validação em tempo real pode ser útil em casos críticos, mas custa latência e chamadas adicionais. Não acrescentar um segundo LLM avaliador por padrão.

### Checklist

- [ ] Extrair orquestração de `/classify` e `/extract` para services.
- [ ] Preservar `create_app(provider)` e a DI já existente.
- [ ] Manter tratamento de HTTP na API e SDK no provider.
- [ ] Testar services sem FastAPI e endpoints com provider falso.
- [ ] Justificar a existência ou ausência de `ChatService`.

---

## 3. Que falhas são transitórias e quando um retry piora a situação?

### Categorias

| Falha | Retry automático? | Motivo |
|---|---|---|
| HTTP 429 / rate limit | **Talvez** | Respeitar `Retry-After` quando disponível; limite de tentativas e prazo total |
| HTTP 500/502/503/504 | **Talvez** | Pode ser falha temporária; usar backoff e jitter |
| Timeout de rede | **Com cautela** | A primeira chamada pode ter sido processada; custo/latência duplicados |
| HTTP 401/403 | **Não** | Credencial ou permissão precisa ser corrigida |
| HTTP 400 / entrada inválida | **Não** | Repetir a mesma requisição não corrige o contrato |
| JSON/schema inválido | **Não automaticamente** | Nova geração pode ajudar, mas é uma política de reparo, não retry de transporte |
| Resultado semanticamente errado | **Não automaticamente** | Precisa de avaliação e estratégia de correção, não repetição cega |

### Pontos do seu `GeminiProvider`

- Validar `max_attempts >= 1`, `backoff_seconds >= 0`, `timeout_ms > 0` e limites máximos razoáveis.
- Seu exponential backoff já existe; avaliar **jitter** para evitar tentativas sincronizadas.
- Injeção de `sleep` facilita testes sem espera real: manter.
- Decidir conscientemente se timeout deve ser repetido (hoje não é).
- Considerar **deadline total** da operação: três tentativas de 30 segundos podem violar o prazo da API.
- Diferenciar `ProviderConfigurationError` de `ProviderAuthenticationError` na criação do client.
- Não repetir operações com efeitos colaterais sem estratégia de idempotência.

### Exercícios

- [ ] Testar 429 seguido de sucesso e verificar quantidade de tentativas.
- [ ] Testar 401 e confirmar ausência de retry.
- [ ] Testar 503 até esgotar tentativas.
- [ ] Testar timeout e documentar política.
- [ ] Testar `max_attempts=0` como erro de configuração imediato.
- [ ] Medir latência máxima estimada incluindo timeouts e backoff.

---

## 4. Quais garantias um JSON Schema oferece e quais não oferece?

### Garante quando validado corretamente

- Estrutura de objeto, campos obrigatórios e tipos declarados.
- Restrições como enums, comprimentos, intervalos e formatos, conforme schema/validador.
- Proibição de chaves extras quando configurada (`extra='forbid'`).
- Rejeição de resposta incompatível, inclusive com `ContractError` controlado.

### Não garante

- Verdade factual: `{"age": 45}` pode ter tipo correto e valor inventado.
- Relevância ou qualidade semântica da classificação.
- Ausência de prompt injection no texto de entrada.
- Que o modelo sempre conseguirá gerar uma resposta válida.
- Que coerções automáticas não ocorrerão: Pydantic pode converter certos valores sem `strict=True`.
- Que toda regra de negócio esteja representada no schema.

### Seu `/extract`

Hoje `(_TYPE_MAP[field_type], ...)` exige o campo, mas não aceita `null` para tipos não opcionais. Para o contrato acordado, usar `(_TYPE_MAP[field_type] | None, ...)`: **a chave continua obrigatória e o valor pode ser nulo**. Atualizar o prompt para não inventar dados ausentes.

Com schemas dinâmicos, documentar a limitação de OpenAPI: `response_model=None` não expressa o schema específico de cada requisição. Um envelope estável como `{"data": {...}}` é uma opção, não uma exigência desta semana.

### Exercícios

- [ ] Testar JSON sintaticamente inválido.
- [ ] Testar chave ausente, chave extra, tipo errado e `null`.
- [ ] Testar `strict=True` e datas, observando diferenças entre validação de objetos Python e JSON.
- [ ] Testar label estruturalmente válido, mas fora dos permitidos.
- [ ] Criar um exemplo estruturalmente válido e semanticamente errado; registrar por que o schema não o detecta.

---

## 5. Que alterações melhoraram testabilidade sem aumentar complexidade desnecessariamente?

### Decisões já acertadas no seu projeto

1. `LLMProvider(Protocol)` desacopla contrato de implementação concreta.
2. `create_app(provider)` permite injetar provider falso em testes de API.
3. `client: _Client | None` permite testar o Gemini adapter com client simulado.
4. `sleep: Callable` permite testar backoff sem atrasos reais.
5. `build_classify_prompt` e `build_extract_prompt` como funções puras são fáceis de testar.
6. Exceções próprias evitam que testes e camadas superiores dependam de classes do SDK.

### Mudanças com bom custo-benefício

- Extrair `ClassificationService` e `ExtractionService` quando reduzirem orquestração nos endpoints.
- Testar contratos do provider e parsing com dados determinísticos.
- Introduzir `StructuredGenerationProvider` somente se o ganho de contrato e integração nativa justificar a implementação.
- Adicionar validação de configuração e testes de erro, sem construir um framework de resiliência.

### Sinais de overengineering

- Interfaces para classes com uma única responsabilidade trivial e sem necessidade de substituição.
- Factories e containers de DI complexos para três endpoints.
- `ChatService` sem nenhuma regra além de `return provider.generate(message)`.
- Criar suporte a embeddings, streaming, agentes ou múltiplos clouds antes de haver consumidor.
- Mocks que reproduzem detalhes internos do SDK em vez de testar comportamentos observáveis.

### Exercícios

- [ ] Rodar testes sem rede e sem API key.
- [ ] Trocar provider real por fake sem alterar código dos services.
- [ ] Testar regras de normalização e extração com funções puras.
- [ ] Verificar que os testes detectam uma regressão proposital.
- [ ] Remover abstrações que não tragam isolamento, clareza ou substituibilidade reais.

---

## Critérios finais da Semana 2

- [ ] Os três endpoints continuam operacionais.
- [ ] Serviços dependem de contratos, não de SDKs ou FastAPI.
- [ ] Extração aceita `null` para informação ausente, sem permitir chaves omitidas.
- [ ] Labels são comparados sem distinção de capitalização, com rejeição de ambiguidades.
- [ ] Erros de infraestrutura e de contrato são distintos e controlados.
- [ ] Política de retry está documentada e testada.
- [ ] Testes unitários e de API rodam offline.
- [ ] Cada abstração adicional tem justificativa concreta.

**Próximo passo:** concluir a refatoração, registrar decisões e então iniciar a Semana 3 (Firestore e Emulator).
