# Semana 2: Arquitetura, contratos e refatoração

> Projeto pessoal `ai-agent-platform` | Meta: 5 sessões de até 90 minutos, podendo concluir antes.

## Contexto

A Semana 1 já implementou `/chat`, `/classify`, `/extract`, `LLMProvider` via `Protocol`, `GeminiProvider`, `FakeLLMProvider`, DI via `create_app(provider)` e `Depends`, tratamento de exceções e testes. **Não reimplementar DI ou Service Layer apenas por formalidade.** Priorizar confiabilidade, contratos e testes.

Esta revisão é baseada apenas nos arquivos compartilhados na conversa, não em uma execução do repositório completo. Antes de alterar comportamentos, conferir os testes existentes e preservar contratos intencionais.

## Objetivos e critérios gerais

- [ ] Manter os três endpoints e contratos HTTP intencionais.
- [ ] Serviços não devem importar `google.genai` ou `GeminiProvider`.
- [ ] Adaptadores traduzem erros do SDK em erros da aplicação.
- [ ] Testes unitários não dependem de rede ou credenciais.
- [ ] Definir claramente regras de extração, classificação e geração estruturada.
- [ ] Executar suíte completa após cada etapa; documentar decisões e trade-offs.

## Dia 1: Contratos de extração e validação

### Problema observado

`parse_extraction` cria campos com `(_TYPE_MAP[field_type], ...)`. O campo é obrigatório e **não aceita `null`** quando o tipo é `int`, `str`, etc. A especificação acordada prevê chave obrigatória com valor nulo se a informação não estiver presente.

### Tarefas

- [ ] Alterar o modelo dinâmico para aceitar valor `None` com chave obrigatória: `(_TYPE_MAP[field_type] | None, ...)`.
- [ ] Ajustar o prompt para exigir todas as chaves e `null` para dados ausentes, sem inventar valores.
- [ ] Testar campos ausentes, chave omitida, chave extra, tipos errados e JSON inválido.
- [ ] Decidir explicitamente entre coerção e validação estrita do Pydantic. Avaliar `ConfigDict(extra="forbid", strict=True)` e particularidades de datas em JSON.
- [ ] Rever validação de nomes de campos e labels, inclusive caracteres especiais e duplicatas.
- [ ] Conferir `structured.py` no arquivo real: a versão colada na conversa parece ter sofrido corrupção de formatação; não presumir erro de sintaxe sem verificar.

**Aceite:** valores ausentes são `null`; campos obrigatórios não podem desaparecer; dados inválidos geram `ContractError` controlado.

## Dia 2: Service Layer sem overengineering

### Situação observada

Os endpoints constroem prompts, chamam o provider e interpretam respostas diretamente. A DI já está bem encaminhada por `create_app(provider)` e `Depends(get_provider)`.

### Tarefas

- [ ] Extrair `ClassificationService` e `ExtractionService` para encapsular orquestração e regras da aplicação.
- [ ] Avaliar se `ChatService` agrega valor real ou seria só um pass-through; registrar decisão.
- [ ] Manter endpoints responsáveis por HTTP, schemas e status codes.
- [ ] Injetar `LLMProvider` nos services, sem instanciar SDKs ali.
- [ ] Preservar `create_app(provider)` como composition root simples.
- [ ] Testar services com `FakeLLMProvider` e rotas com provider injetado.

**Aceite:** nenhum service importa o SDK Google; testes de services rodam offline; endpoints permanecem compatíveis.

## Dia 3: Contratos de geração estruturada

### Questão arquitetural

`LLMProvider.generate(prompt: str) -> str` serve para texto livre, mas `/classify` e `/extract` exigem JSON validado. Decidir se basta gerar texto + validar ou se vale introduzir uma capacidade opcional de structured output nativo.

### Tarefas

- [ ] Comparar: `generate()` textual + `parse_structured()` versus geração estruturada nativa do provider.
- [ ] Se houver benefício demonstrável, propor contrato adicional (`StructuredLLMProvider` ou método `generate_structured`) sem obrigar todos os providers a suportá-lo.
- [ ] Evitar vazar objetos específicos do Gemini para os services.
- [ ] Definir comportamento quando o provider não oferece structured output nativo.
- [ ] Testar equivalência de contratos e erros de saída malformada.
- [ ] Documentar por que a opção escolhida é adequada ao escopo atual.

**Aceite:** decisão justificada; validação continua sob controle da aplicação, mesmo com schema fornecido ao modelo.

## Dia 4: Resiliência, configuração e concorrência

### Pontos identificados em `GeminiProvider`

- `max_attempts` não é validado: zero tentativas produz mensagem enganosa.
- `backoff_seconds` e `timeout_ms` devem ter limites válidos.
- Retry cobre 429 e indisponibilidade, mas não timeout; isso pode ser uma decisão correta, desde que explícita.
- Backoff exponencial sem jitter pode sincronizar tentativas de múltiplos clientes.
- `_build_client` classifica qualquer falha de construção como erro de autenticação; avaliar `ProviderConfigurationError` e não mascarar bugs.
- `generate` é síncrono; rotas `def` do FastAPI são apropriadas para operações bloqueantes, enquanto `async def` chamando código síncrono pode bloquear o event loop.

### Tarefas

- [ ] Validar `max_attempts >= 1`, `backoff_seconds >= 0`, `timeout_ms > 0`, com limites operacionais razoáveis.
- [ ] Documentar política de retry, orçamento total e se timeout deve ou não ser repetido.
- [ ] Avaliar jitter com gerador injetável para testes determinísticos.
- [ ] Distinguir erro de configuração de erro de autenticação.
- [ ] Verificar se `httpx2` é dependência intencional; remover se desnecessária, após verificar o ambiente.
- [ ] Confirmar o lifecycle do client e se precisa de fechamento explícito.
- [ ] Revisar concorrência do FastAPI sem migrar para async sem necessidade.

**Aceite:** configuração inválida falha cedo; testes de retries não esperam tempo real; erros têm categorias coerentes.

## Dia 5: Testes de contrato e revisão final

- [ ] Testar `GeminiProvider` com cliente falso: sucesso, 401/403, 429, 5xx, timeout, resposta vazia e erro inesperado.
- [ ] Testar contagem de tentativas e backoff, inclusive casos sem retry.
- [ ] Testar `/classify`: label permitido, label fora da lista, entrada inválida e conteúdo malicioso como dado.
- [ ] Testar `/extract`: null, tipos, chaves faltantes e extras, JSON inválido e dados ambíguos.
- [ ] Testar handlers HTTP e ausência de segredos nas respostas.
- [ ] Rodar lint, type checking e todos os testes; revisar cobertura por comportamento, não apenas porcentagem.
- [ ] Registrar mudanças de contrato em `docs/` e atualizar exemplos no README.

**Aceite final:** testes passam offline; provider pode ser substituído; respostas e falhas seguem contratos documentados; não houve refatoração desnecessária.

## Ordem de prioridade se terminar em menos de uma semana

1. **Essencial:** `null` na extração, testes de contrato, validação de configuração e separação das regras de negócio.
2. **Importante:** política de retry/erros, validação estrita e análise de concorrência.
3. **Opcional:** jitter, structured output nativo, abstrações adicionais de capabilities.

## Dúvidas a responder no diário técnico

1. O `LLMProvider` deve ser textual ou expressar capacidades distintas?
2. Qual é a fronteira entre provider, service e endpoint?
3. Que falhas são transitórias e quando um retry piora a situação?
4. Quais garantias um schema JSON oferece e quais não oferece?
5. Que alterações melhoraram testabilidade sem aumentar complexidade desnecessariamente?

## Próxima etapa

Quando concluir, compartilhar o resumo das decisões, testes e eventuais trechos alterados para revisão. Depois seguir para **Semana 3: Firestore, Emulator e persistência**, sem antecipar a integração nesta semana.

## Segurança

Este documento é material de estudo pessoal. Não adicionar código, credenciais, logs, prompts ou informações internas de clientes ou do empregador ao repositório pessoal. Revisar mudanças antes do push.
