# Plano de estudos de Engenharia de IA — 8 semanas

> **Perfil-alvo:** engenheiro de software experiente, Python avançado, experiência com AWS e GCP, possível atuação em Azure, histórico em fullstack e SDET.  
> **Disponibilidade:** 1h30 por dia, 5 dias por semana (7h30 semanais), com sábado opcional para recuperação.  
> **Foco:** competências práticas do Squad 1 — aplicações com LLMs, arquitetura, PromptOps, Firestore, avaliação, agentes, observabilidade e entrega.  
> **Fora do escopo inicial:** FinOps, chargeback/showback, otimização financeira detalhada e treinamento de modelos do zero.  
> **Versão:** 1.0 — 3 de dezembro de 2026.

---

## 1. Resultado esperado

Ao fim das oito semanas, você terá construído uma **AI Agent Platform** pequena, mas com características de produção:

- API assíncrona em Python e FastAPI;
- contratos tipados com Pydantic;
- abstração de provedor de LLM;
- Prompt Service e Prompt Repository desacoplados;
- Prompt Registry com versões imutáveis, aprovação e rollback;
- persistência em Firestore e alternativa em memória;
- suíte de avaliação com dataset sintético;
- agente com ferramentas, limites e autorização explícita;
- logs estruturados, traces e métricas técnicas;
- CI com lint, tipos, testes, avaliação e secret scanning;
- documentação de decisões arquiteturais e operação local.

O objetivo **não** é reproduzir nenhum produto, arquitetura ou código da empresa. O projeto será totalmente genérico, baseado em documentação pública e dados sintéticos.

### Critério global de conclusão

Você deve conseguir demonstrar, em uma execução limpa:

1. `make setup` ou comando equivalente prepara o ambiente;
2. `make test` executa testes unitários e de integração;
3. `make eval` compara versões de prompts e aplica um quality gate;
4. `make run` inicia a API local;
5. um fluxo cria um prompt, publica uma versão, executa um agente e gera trace;
6. nenhum segredo, dado real ou artefato corporativo está no histórico Git;
7. outro desenvolvedor consegue reproduzir tudo usando apenas o `README.md`.

---

## 2. Estratégia de estudo ajustada ao seu perfil

### Não revisar o que você já domina

Não reserve semanas para sintaxe Python, REST, Git, Docker, Linux ou testes básicos. Use sua base para aprofundar as particularidades de sistemas probabilísticos:

- fronteiras entre código determinístico e saída de modelo;
- contratos, validação e retries em integrações com LLMs;
- avaliação estatística e regressão de prompts;
- segurança de ferramentas e contexto;
- versionamento conjunto de prompt, modelo, dataset e aplicação;
- observabilidade sem vazamento de conteúdo sensível.

### Python avançado como acelerador

O projeto deve usar, deliberadamente:

- `Protocol` ou ABCs para portas de repositório e provedor;
- typing estrito e modelos Pydantic;
- `asyncio`, timeouts e cancelamento;
- injeção de dependência no composition root;
- fakes determinísticos e contract tests;
- fixtures/factories em pytest;
- testes parametrizados e property-based opcionais;
- exceções de domínio separadas das exceções de infraestrutura.

### Estratégia multicloud sem triplicar o trabalho

Use **GCP como trilha principal**, porque Firestore e seu emulador fazem parte do objetivo. Trate AWS e Azure como mapeamentos de arquitetura, não como três implementações completas.

| Capacidade | Implementação principal | Ponte AWS | Ponte Azure |
|---|---|---|---|
| LLM | Vertex AI/Gemini ou fake local | Amazon Bedrock | Microsoft Foundry/Azure OpenAI |
| Persistência NoSQL | Firestore | DynamoDB | Cosmos DB |
| Segredos | ADC + Secret Manager, se necessário | IAM roles + Secrets Manager | Managed Identity + Key Vault |
| Observabilidade | OpenTelemetry | CloudWatch/X-Ray | Application Insights/Azure Monitor |
| Execução | local/Docker; deploy opcional | ECS/Lambda/App Runner | Container Apps/Functions |

**Regra:** implemente uma interface de `LLMProvider` e uma de `PromptRepository`. Faça uma implementação real principal e mantenha as equivalências AWS/Azure em ADRs curtos. Só implemente um segundo provedor se terminar a entrega semanal antes do prazo.

---

## 3. Rotina de 1h30 por dia

### Sessão padrão

| Bloco | Tempo | Atividade |
|---|---:|---|
| Conceito orientado à tarefa | 15 min | Ler documentação estritamente necessária para o trabalho do dia |
| Implementação | 50 min | Escrever, executar e depurar código |
| Testes/avaliação | 20 min | Criar ou melhorar testes e critérios de aceitação |
| Diário técnico | 5 min | Registrar decisão, dúvida e próximo passo |

A proporção é intencional: cerca de **78% do tempo é prática e verificação**, adequada ao seu nível.

### Cadência semanal

- **Dia 1 — desenho:** spike curto, contratos e critérios de aceitação;
- **Dia 2 — caminho feliz:** primeira implementação executável;
- **Dia 3 — falhas e bordas:** timeouts, validações, autorização e erros;
- **Dia 4 — testes/eval:** cobertura de comportamento, não apenas linhas;
- **Dia 5 — integração:** refatoração, documentação, demo e retrospectiva;
- **Sábado opcional:** até 90 minutos para recuperar atraso; não iniciar escopo novo;
- **Domingo:** descanso.

### Diário técnico mínimo

Ao final de cada sessão, acrescente em `docs/diary/week-N.md`:

```markdown
## AAAA-MM-DD
- Entreguei:
- Verifiquei com:
- Decisão/dúvida:
- Próximo passo:
```

---

## 4. Projeto-guia e estrutura do repositório

Nome sugerido: `ai-agent-platform-lab`.

```text
ai-agent-platform-lab/
├── app/
│   ├── api/
│   │   ├── dependencies.py
│   │   └── routes/
│   ├── domain/
│   │   ├── models/
│   │   ├── errors.py
│   │   └── protocols.py
│   ├── services/
│   │   ├── prompt_service.py
│   │   ├── evaluation_service.py
│   │   └── agent_service.py
│   ├── repositories/
│   │   ├── memory_prompt_repository.py
│   │   └── firestore_prompt_repository.py
│   ├── providers/
│   │   ├── fake_llm_provider.py
│   │   └── vertex_llm_provider.py
│   ├── observability/
│   ├── settings.py
│   └── main.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   └── evals/
├── datasets/
│   └── synthetic/
├── docs/
│   ├── adr/
│   ├── diagrams/
│   ├── diary/
│   ├── security.md
│   └── runbook.md
├── scripts/
├── .github/workflows/
├── .env.example
├── .gitignore
├── .pre-commit-config.yaml
├── compose.yaml
├── Makefile
├── pyproject.toml
├── README.md
└── SECURITY.md
```

### Regras arquiteturais

1. `domain` não importa FastAPI, SDK de nuvem nem Firestore;
2. `services` dependem de `Protocol`, não de implementações;
3. `repositories` e `providers` encapsulam SDKs externos;
4. o composition root escolhe implementações via configuração;
5. testes unitários usam fakes e não acessam rede;
6. testes de integração usam emulador ou recursos efêmeros;
7. todo dataset do repositório é sintético e identificável como tal.

---

## 5. Plano de oito semanas

## Semana 1 — Integração robusta com LLMs

**Objetivo:** transformar conhecimento conceitual em uma integração tipada, assíncrona, observável e testável.

### Conteúdo essencial

- mensagens de sistema/usuário e limites de contexto;
- parâmetros de geração e não determinismo;
- structured output e validação;
- tool/function calling como contrato;
- timeout, retry com backoff, rate limit e idempotência;
- classificação de erros: cliente, provedor, contrato e conteúdo;
- riscos de prompt injection na entrada.

### Trabalho diário

- [ ] **Dia 1:** criar `pyproject.toml`, FastAPI, Pydantic, pytest, Ruff e mypy/pyright; definir `LLMProvider` e modelos de request/response.
- [ ] **Dia 2:** implementar `FakeLLMProvider` determinístico e endpoints `POST /chat`, `POST /extract` e `POST /classify`.
- [ ] **Dia 3:** implementar provedor real principal com timeout, mapeamento de exceções e retry apenas para falhas transitórias.
- [ ] **Dia 4:** testar schema inválido, timeout, rate limit, resposta vazia e cancelamento; parametrizar casos.
- [ ] **Dia 5:** documentar o fluxo, adicionar correlation ID e demonstrar os três endpoints.

### Entrega

API funcional com provedor fake e um provedor real, sem acoplamento do domínio ao SDK.

### Critérios de aceitação

- [ ] structured output inválido nunca chega silenciosamente ao chamador;
- [ ] timeout tem limite explícito e teste;
- [ ] erros não expõem prompt completo nem credenciais;
- [ ] o fake permite testes offline reproduzíveis;
- [ ] troca do provedor exige apenas configuração no composition root.

### Ponte multicloud

Crie `docs/adr/0001-llm-provider.md` comparando autenticação e chamada do Vertex AI, Bedrock e Microsoft Foundry/Azure OpenAI. Não implemente os três.

---

## Semana 2 — Arquitetura para sistemas de IA

**Objetivo:** consolidar as fronteiras entre API, Service, Repository, Provider e Registry.

### Conteúdo essencial

- Clean Architecture e Ports & Adapters;
- `Protocol`, generics e dependency inversion;
- Repository Pattern e Service Layer;
- domínio versus infraestrutura;
- composição explícita e configuração tipada;
- contract tests entre fakes e implementações reais.

### Trabalho diário

- [ ] **Dia 1:** desenhar um C4 de contexto/contêiner genérico e registrar as fronteiras.
- [ ] **Dia 2:** implementar `PromptRepository` e `InMemoryPromptRepository`.
- [ ] **Dia 3:** implementar `PromptService` e injeção via FastAPI dependencies/composition root.
- [ ] **Dia 4:** criar testes de contrato que toda implementação de repositório deve passar.
- [ ] **Dia 5:** refatorar acoplamentos, revisar import graph e escrever ADR sobre persistência.

### Entrega

Arquitetura desacoplada com testes unitários e contract tests.

### Critérios de aceitação

- [ ] `PromptService` não importa Firestore;
- [ ] API não contém regra de negócio;
- [ ] fake e implementação em memória passam pelo mesmo contrato;
- [ ] falhas de infraestrutura são traduzidas para erros da aplicação;
- [ ] provider e repository podem ser substituídos sem alterar casos de uso.

---

## Semana 3 — Firestore e desenvolvimento local seguro

**Objetivo:** persistir prompts em Firestore e dominar o ciclo local com emulador.

### Conteúdo essencial

- collections, documents, consultas e índices;
- transações, concorrência e idempotência;
- Google Cloud Client Libraries;
- Application Default Credentials e service accounts;
- Firestore Emulator;
- diferenças entre emulador e serviço real;
- isolamento de testes e limpeza de estado.

### Trabalho diário

- [ ] **Dia 1:** modelar coleções/documentos, IDs e índices; registrar trade-offs versus DynamoDB/Cosmos DB.
- [ ] **Dia 2:** implementar CRUD em `FirestorePromptRepository`.
- [ ] **Dia 3:** iniciar Firestore Emulator via script/compose e configurar `FIRESTORE_EMULATOR_HOST` somente no ambiente local.
- [ ] **Dia 4:** executar contract tests contra memória e emulador; testar concorrência/transação.
- [ ] **Dia 5:** criar endpoints `POST/GET/PUT/DELETE /prompts`, documentação e runbook local.

### Entrega

Prompt Service com persistência real no emulador e testes de integração reproduzíveis.

### Critérios de aceitação

- [ ] nenhum teste local exige credencial de nuvem;
- [ ] configuração impede uso acidental de projeto real durante testes;
- [ ] dados são apagados/isolados entre cenários;
- [ ] operações concorrentes têm comportamento definido;
- [ ] todos os exemplos usam conteúdo sintético.

### Ponte multicloud

Adicione uma tabela curta no ADR: particionamento, consistência, transações e emulação local em Firestore, DynamoDB e Cosmos DB.

---

## Semana 4 — PromptOps e Prompt Registry

**Objetivo:** tratar prompts como artefatos versionados, avaliáveis e promovíveis.

### Conteúdo essencial

- prompt template e variáveis tipadas;
- versão de prompt versus versão da aplicação e do modelo;
- estados `DRAFT`, `TESTING`, `APPROVED`, `DEPRECATED`;
- versões publicadas imutáveis;
- aprovação, rollback e auditoria;
- seleção/pinning de versão por agente;
- compatibilidade de schema.

### Trabalho diário

- [ ] **Dia 1:** definir agregado `Prompt`, `PromptVersion`, estados e invariantes.
- [ ] **Dia 2:** implementar criação de versão e imutabilidade após publicação.
- [ ] **Dia 3:** implementar transições de estado, aprovação e rollback.
- [ ] **Dia 4:** integrar agente a uma versão fixa e testar que atualização do Registry não altera o agente sem promoção explícita.
- [ ] **Dia 5:** documentar modelo de auditoria e expor endpoints do Registry.

### Endpoints mínimos

```http
POST /prompts
POST /prompts/{id}/versions
GET  /prompts/{id}/versions
POST /prompts/{id}/approve
POST /prompts/{id}/evaluate
POST /agents/{id}/promote-prompt
```

### Entrega

Prompt Registry com versionamento, aprovação, rollback e pinning.

### Critérios de aceitação

- [ ] versão aprovada não pode ser alterada;
- [ ] toda promoção registra ator lógico, timestamp e versão anterior/nova;
- [ ] rollback aponta para versão existente e aprovada;
- [ ] agente não muda de comportamento por “latest” implícito;
- [ ] mudanças incompatíveis de variáveis falham antes da execução.

---

## Semana 5 — Testes e avaliação de sistemas probabilísticos

**Objetivo:** aplicar sua experiência de SDET a regressão de prompts e qualidade de LLMs.

### Conteúdo essencial

- testes determinísticos versus avaliação probabilística;
- golden datasets e dados sintéticos;
- exact/semantic match, relevância, groundedness e factualidade;
- schema conformance e forbidden claims;
- LLM-as-a-judge e seus vieses;
- revisão humana e amostragem;
- baseline, tolerâncias e quality gates;
- repetição de execuções e variância.

### Trabalho diário

- [ ] **Dia 1:** definir uma taxonomia de falhas e formato JSONL do dataset.
- [ ] **Dia 2:** criar 30 casos sintéticos com `expected_facts`, `forbidden_claims`, schema e tags.
- [ ] **Dia 3:** implementar métricas determinísticas e relatório por categoria.
- [ ] **Dia 4:** comparar duas versões de prompt com múltiplas execuções; calcular taxa de sucesso e regressões.
- [ ] **Dia 5:** adicionar quality gate à aprovação de prompt e registrar limitações do avaliador.

### Exemplo de caso

```json
{
  "id": "sla-001",
  "input": "Qual é o prazo de atendimento do plano fictício Bronze?",
  "expected_facts": ["5 dias úteis"],
  "forbidden_claims": ["atendimento imediato"],
  "tags": ["factuality", "sla"],
  "synthetic": true
}
```

### Entrega

Suíte automatizada de avaliação e relatório comparativo entre versões.

### Critérios de aceitação

- [ ] dataset contém apenas informações fictícias;
- [ ] quality gate tem limiares documentados e justificáveis;
- [ ] regressões críticas bloqueiam aprovação;
- [ ] resultado separa falha de infraestrutura de falha de qualidade;
- [ ] avaliação não depende exclusivamente de LLM-as-a-judge.

---

## Semana 6 — Agentes, ferramentas e segurança de execução

**Objetivo:** implementar um agent loop simples sem esconder o funcionamento em framework complexo.

### Conteúdo essencial

- tool calling e validação de argumentos;
- loop, estado e limites de execução;
- autorização por ferramenta e princípio do menor privilégio;
- idempotência e side effects;
- timeout, cancelamento e circuit breaker;
- human-in-the-loop;
- prompt injection e conteúdo não confiável;
- separação entre dados e instruções.

### Trabalho diário

- [ ] **Dia 1:** definir `Tool` tipada, allowlist e política de autorização.
- [ ] **Dia 2:** implementar loop `LLM → chamada de ferramenta → resultado → LLM`.
- [ ] **Dia 3:** adicionar `max_steps`, timeout, orçamento de chamadas e cancelamento.
- [ ] **Dia 4:** testar argumentos malformados, ferramenta não autorizada, repetição, timeout e injection.
- [ ] **Dia 5:** adicionar aprovação humana simulada para uma ferramenta com side effect e documentar o threat model.

### Ferramentas sintéticas sugeridas

```python
tools = [
    search_public_docs,
    get_prompt_version,
    get_current_date,
    create_demo_ticket,
]
```

`create_demo_ticket` deve escrever apenas em um repositório local/fake e exigir aprovação.

### Entrega

Agente com ferramentas, controles explícitos e suíte de testes de abuso.

### Critérios de aceitação

- [ ] modelo não escolhe livremente funções fora da allowlist;
- [ ] argumentos passam por schema e autorização;
- [ ] loop sempre termina por condição explícita;
- [ ] side effect possui idempotency key e aprovação;
- [ ] conteúdo retornado por ferramenta é tratado como dado não confiável.

---

## Semana 7 — Observabilidade e operação

**Objetivo:** tornar execuções diagnosticáveis sem registrar conteúdo sensível.

### Conteúdo essencial

- logs estruturados, métricas e distributed tracing;
- OpenTelemetry e correlation IDs;
- spans de provedor, ferramenta, repository e avaliação;
- latência, erros, retries e contagem de chamadas;
- amostragem, retenção e redaction;
- conceitos de SRE: SLI, SLO, alertas e runbooks;
- integração conceitual com Datadog ou Azure Monitor/Application Insights.

### Trabalho diário

- [ ] **Dia 1:** definir esquema de telemetria e política de redaction.
- [ ] **Dia 2:** instrumentar request, provider, repository e tool calls com OpenTelemetry.
- [ ] **Dia 3:** registrar métricas técnicas e propagar `trace_id`.
- [ ] **Dia 4:** simular timeout do modelo, indisponibilidade do Firestore e schema inválido; investigar apenas com logs/traces.
- [ ] **Dia 5:** escrever `docs/runbook.md` e um SLO inicial de disponibilidade/latência para o laboratório.

### Evento mínimo

```json
{
  "trace_id": "generated-at-runtime",
  "agent_id": "assistant-demo",
  "prompt_version": "2.1.0",
  "provider": "fake-or-configured-provider",
  "latency_ms": 820,
  "status": "success",
  "content_logged": false
}
```

### Entrega

Aplicação instrumentada, com três falhas reproduzíveis e runbook de diagnóstico.

### Critérios de aceitação

- [ ] logs não armazenam prompts, respostas, tokens, chaves ou PII por padrão;
- [ ] `trace_id` conecta API, service, provider e repository;
- [ ] retry é visível e distinguível de chamada inicial;
- [ ] runbook permite localizar a camada da falha;
- [ ] telemetria pode ser exportada sem mudar regras de domínio.

### Azure opcional

Se Azure for confirmado no trabalho, use o tempo opcional para exportar traces de um ambiente pessoal/sandbox ao Azure Monitor/Application Insights. Não conecte o laboratório a assinaturas ou tenants corporativos sem autorização.

---

## Semana 8 — CI/CD, ambientes e demonstração final

**Objetivo:** consolidar o laboratório em um sistema reproduzível, verificável e seguro.

### Conteúdo essencial

- configuração `LOCAL`, `DEV`, `UAT` e `PRD` sem segredos no código;
- CI, quality gates, health/readiness e rollback;
- dependabot/dependency review e secret scanning;
- SBOM e pinning de dependências, quando viável;
- checklist de release e evidência de testes;
- documentação operacional e arquitetural.

### Trabalho diário

- [ ] **Dia 1:** consolidar configurações tipadas e `.env.example`; validar falha segura quando falta segredo.
- [ ] **Dia 2:** criar pipeline com lint, typing, unit, integration e eval.
- [ ] **Dia 3:** adicionar secret scanning, dependency scanning e build de container sem segredos.
- [ ] **Dia 4:** executar clean-room test em novo clone; corrigir documentação e reprodutibilidade.
- [ ] **Dia 5:** gravar uma demo local curta ou escrever roteiro; fechar retrospectiva e backlog de 30 dias.

### Pipeline mínimo

1. formatação/lint;
2. type checking;
3. testes unitários;
4. testes de contrato;
5. testes de integração com Firestore Emulator;
6. avaliação de prompts;
7. secret scanning/dependency scanning;
8. build do container;
9. geração do relatório de qualidade.

### Entrega final

Plataforma demonstrável, segura por padrão, com Prompt Registry, avaliação, agente, persistência e observabilidade.

### Critérios de aceitação

- [ ] novo clone passa por setup documentado;
- [ ] CI não depende de segredo para testes offline;
- [ ] nenhum artefato corporativo está no repositório ou histórico;
- [ ] falha em quality gate bloqueia promoção;
- [ ] README contém arquitetura, execução, testes, avaliação e limitações;
- [ ] backlog futuro separa “necessário” de “curiosidade”.

---

## 6. Matriz de progresso

| Marco | Evidência | Semana-alvo |
|---|---|---:|
| Integração autônoma | LLM real + fake, contratos e tratamento de falhas | 1 |
| Arquitetura substituível | Provider/Repository trocáveis e contract tests | 2–3 |
| PromptOps | versões imutáveis, promoção e rollback | 4 |
| Qualidade de IA | dataset, métricas, comparação e gate | 5 |
| Agentes seguros | allowlist, limites, autorização e testes de abuso | 6 |
| Prontidão operacional | traces, redaction, simulação de falhas e runbook | 7 |
| Reprodutibilidade | pipeline e clean-room test | 8 |

### Rubrica semanal (0–2 por item)

- **Execução:** 0 não roda; 1 roda parcialmente; 2 reproduzível.
- **Testes:** 0 ausentes; 1 caminho feliz; 2 falhas e contratos cobertos.
- **Arquitetura:** 0 acoplada; 1 parcialmente separada; 2 fronteiras claras.
- **Segurança:** 0 risco aberto; 1 mitigação manual; 2 padrão seguro automatizado.
- **Documentação:** 0 ausente; 1 incompleta; 2 permite continuidade.

**Meta:** pelo menos 8/10 antes de avançar. Se ficar abaixo, use o sábado para fechar lacunas, sem aumentar o escopo.

---

## 7. Compartilhamento seguro entre máquinas

## Princípio central: compartilhe o laboratório, nunca o ambiente corporativo

O repositório pessoal deve ser um projeto independente, criado e executado na máquina pessoal. Ele **não deve** ser um canal de sincronização, backup ou acesso ao computador da empresa.

### Não fazer

- não instalar ou usar Tailscale, ZeroTier, ngrok, Syncthing, Resilio, RDP, VNC, SSH reverso, port forwarding ou ferramentas similares para acessar a máquina corporativa;
- não compartilhar pastas via SMB/NFS entre as máquinas;
- não conectar o disco da empresa à máquina pessoal nem montar armazenamento pessoal na máquina corporativa;
- não sincronizar diretórios de trabalho corporativos com OneDrive pessoal, Dropbox, Google Drive pessoal ou GitHub pessoal;
- não copiar código, prompts, tickets, logs, datasets, diagramas, documentos, screenshots, nomes internos, URLs, IDs ou configurações de cliente;
- não colar conteúdo corporativo em assistentes de IA pessoais;
- não reutilizar tokens, service accounts, certificados ou arquivos de configuração do trabalho;
- não criar “exemplos anonimizados” a partir de dados de cliente: use dados sintéticos criados do zero.

### Fluxo recomendado

1. **Desenvolva e versione apenas na máquina pessoal.**
2. Use uma conta GitHub pessoal com MFA/passkey e repositório **privado por padrão**.
3. Use dados, prompts e nomes explicitamente fictícios.
4. Estude documentação pública no computador pessoal.
5. No trabalho, aplique apenas o conhecimento conceitual; não transfira arquivos entre os ambientes.
6. Se precisar consultar o plano no computador corporativo, prefira uma cópia aprovada pela empresa ou acesso web permitido, sem clone local e sem download — somente se a política interna autorizar.
7. Se a empresa exigir que qualquer treinamento relacionado ao trabalho fique em ambiente corporativo, mantenha uma versão separada em InnerSource e não faça espelhamento automático para o repositório pessoal.

### Regra de decisão para cada arquivo

Antes de `git add`, responda:

1. Eu criei este conteúdo integralmente fora do contexto de cliente?
2. Todos os dados são sintéticos ou públicos e têm fonte permitida?
3. Não há nomes internos, arquitetura real, conversa, ticket, log ou screenshot?
4. Eu poderia explicar publicamente como criei o arquivo sem revelar o trabalho?
5. Meu contrato e as políticas de IP/open source permitem armazená-lo na conta escolhida?

Se qualquer resposta for “não” ou “não sei”, **não faça commit**. Mantenha o conteúdo fora do repositório e valide com o canal oficial de Segurança/Legal/OSPO.

## Separação de identidades Git

Mesmo na máquina pessoal, se você usar mais de uma identidade, separe por diretório:

```text
~/src/personal/
~/src/company-approved/
~/src/client-a/
```

No `~/.gitconfig`:

```ini
[includeIf "gitdir:~/src/personal/"]
    path = ~/.gitconfig-personal

[includeIf "gitdir:~/src/company-approved/"]
    path = ~/.gitconfig-company
```

Em `~/.gitconfig-personal`:

```ini
[user]
    name = Seu Nome
    email = seu-email-pessoal@example.com
```

Em `~/.gitconfig-company`:

```ini
[user]
    name = Seu Nome
    email = seu-email-corporativo@example.com
```

Verifique antes de cada primeiro push:

```bash
git config --show-origin --get user.email
git remote -v
git status --short
```

### Credenciais

- use uma chave SSH ou credencial HTTPS diferente por identidade;
- proteja a chave com passphrase e agente local;
- habilite MFA/passkey na conta GitHub;
- prefira tokens de escopo mínimo e prazo curto;
- nunca salve token em `.env`, shell history, notebook ou URL remota;
- não reutilize credencial corporativa no repositório pessoal;
- mantenha perfis separados no VS Code e confirme a conta ativa antes de usar GitHub/Copilot.

Exemplo de aliases SSH na máquina pessoal:

```sshconfig
Host github-personal
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_personal
    IdentitiesOnly yes

Host github-company
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_company
    IdentitiesOnly yes
```

Remote pessoal:

```bash
git remote set-url origin git@github-personal:SEU_USUARIO/ai-agent-platform-lab.git
```

> Use o bloco corporativo apenas quando isso for autorizado pela empresa. Não copie chaves ou credenciais do equipamento corporativo.

## Repositório seguro por padrão

### `.gitignore` inicial

```gitignore
# Secrets and local config
.env
.env.*
!.env.example
*.pem
*.key
*.p12
*.pfx
credentials*.json
service-account*.json
application_default_credentials.json

# Cloud and tooling state
.gcloud/
.aws/
.azure/
.terraform/
*.tfstate
*.tfstate.*

# Python
.venv/
__pycache__/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/
dist/
build/

# Editors and OS
.vscode/*.local.json
.idea/
.DS_Store
Thumbs.db

# Local data and telemetry
local-data/
logs/
traces/
*.sqlite3
*.db
*.har
*.pcap
```

### `.env.example`

Inclua somente nomes e valores fictícios:

```dotenv
APP_ENV=local
LLM_PROVIDER=fake
GOOGLE_CLOUD_PROJECT=demo-local-project
FIRESTORE_EMULATOR_HOST=127.0.0.1:8080
LOG_CONTENT=false
```

### Controles automatizados

- pre-commit com Gitleaks ou detect-secrets;
- secret scanning e push protection do GitHub, quando disponíveis;
- dependency review/Dependabot;
- branch protection e revisão antes de publicar;
- permissões mínimas do GitHub Actions;
- actions fixadas por versão ou SHA conforme sua política;
- artefatos de CI sem `.env`, logs brutos ou credenciais;
- histórico Git revisado antes de mudar o repositório para público.

Exemplo de permissões mínimas no workflow:

```yaml
permissions:
  contents: read
```

Para novos jobs, adicione apenas a permissão indispensável.

## Se um segredo for commitado

1. **Revogue/rotacione imediatamente** no provedor; apagar o commit não invalida o segredo.
2. Verifique logs de uso e escopo da credencial.
3. Remova do histórico com ferramenta apropriada, se necessário.
4. Faça novo scan completo.
5. Registre o incidente pelo canal oficial se a credencial ou o conteúdo for corporativo.
6. Não publique detalhes do incidente no repositório.

## Tornar o repositório público

Mantenha privado até concluir uma revisão específica:

- [ ] nenhuma relação com cliente ou código do trabalho;
- [ ] contrato/política de propriedade intelectual revisado;
- [ ] licença escolhida conscientemente;
- [ ] dependências e licenças analisadas;
- [ ] histórico inteiro escaneado, não apenas a branch atual;
- [ ] issues, actions logs, releases e artefatos revisados;
- [ ] autorização de OSPO/Legal obtida se a política exigir.

Se houver qualquer possibilidade de o conteúdo derivar de trabalho interno, **não publique pela conta pessoal**. Use o processo corporativo de InnerSource/open source.

---

## 8. Checklist de bootstrap do repositório

### Dia zero — máquina pessoal

- [ ] criar diretório em `~/src/personal/ai-agent-platform-lab`;
- [ ] confirmar identidade com `git config --show-origin --get user.email`;
- [ ] criar repositório privado;
- [ ] ativar MFA/passkey;
- [ ] ativar secret scanning/push protection, se disponível;
- [ ] adicionar `.gitignore`, `.env.example`, `SECURITY.md` e licença adequada;
- [ ] configurar pre-commit e scanner de segredos;
- [ ] criar ambiente virtual local;
- [ ] fazer o primeiro commit sem credenciais;
- [ ] clonar em diretório temporário e validar que o projeto não depende de arquivos ocultos.

### Verificação rápida antes de cada push

```bash
git diff --cached --check
git diff --cached --name-only
git grep -nEi '(api[_-]?key|secret|token|password|BEGIN .*PRIVATE KEY)' -- . ':!*.md' || true
git config --get user.email
git remote -v
```

Esse grep é apenas uma barreira adicional; não substitui um scanner de segredos.

---

## 9. Materiais de referência

Use documentação sob demanda; evite consumir cursos completos antes de implementar.

| Tema | Recurso |
|---|---|
| FastAPI | <https://fastapi.tiangolo.com/> |
| Pydantic | <https://docs.pydantic.dev/> |
| pytest | <https://docs.pytest.org/> |
| Ruff | <https://docs.astral.sh/ruff/> |
| mypy | <https://mypy.readthedocs.io/> |
| Firestore Emulator | <https://docs.cloud.google.com/firestore/native/docs/emulator> |
| Vertex AI | <https://cloud.google.com/vertex-ai/generative-ai/docs> |
| Amazon Bedrock | <https://docs.aws.amazon.com/bedrock/> |
| Microsoft Foundry | <https://learn.microsoft.com/azure/ai-foundry/> |
| Tracing no Microsoft Foundry | <https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup> |
| OpenTelemetry Python | <https://opentelemetry.io/docs/languages/python/> |
| GitHub push protection | <https://docs.github.com/code-security/concepts/secret-security/push-protection> |
| GitHub Actions security | <https://docs.github.com/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions> |
| OWASP Top 10 for LLM Applications | <https://genai.owasp.org/llm-top-10/> |

### Referências internas a consultar antes de compartilhar ou publicar

Procure as versões vigentes nos canais corporativos:

- política de Open Source e propriedade intelectual;
- procedimento de InnerSource e publicação externa;
- padrão de engenharia/gestão de segredos;
- orientação de múltiplas contas GitHub, Git Credential Manager e perfis VS Code;
- política de BYOD e uso de equipamentos pessoais;
- processo oficial de reporte de incidente de segurança.

Política interna sempre prevalece sobre este plano.

---

## 10. O que permanece fora do plano

Não priorizar nestas oito semanas:

- FinOps, chargeback/showback e dashboards financeiros;
- BigQuery para análise de custos;
- otimização financeira detalhada de tokens;
- treinamento de foundation models do zero;
- fine-tuning avançado;
- Kubernetes avançado;
- frameworks de agentes complexos antes de dominar o loop básico;
- replicação completa em AWS, GCP e Azure.

### Backlog pós-plano sugerido

1. RAG com avaliação de retrieval e groundedness;
2. segurança ofensiva de agentes e red teaming;
3. implementação alternativa em Azure, se o trabalho confirmar essa nuvem;
4. filas/eventos e execução assíncrona durável;
5. policy-as-code para ferramentas;
6. deploy em sandbox pessoal com IaC;
7. carga, resiliência e chaos testing;
8. avaliação contínua com feedback humano.

---

## 11. Roteiro da demo final

1. Iniciar Firestore Emulator e API.
2. Criar um prompt em `DRAFT`.
3. Criar a versão `1.0.0` e executar avaliação.
4. Aprovar a versão após o quality gate.
5. Associar um agente à versão aprovada.
6. Executar uma pergunta que exige ferramenta permitida.
7. Exibir resposta validada e trace sem conteúdo sensível.
8. Criar versão `1.1.0` com regressão proposital.
9. Demonstrar o bloqueio do quality gate.
10. Simular timeout e usar runbook/traces para localizar a falha.
11. Executar pipeline local/CI e mostrar a reprodutibilidade.

### Perguntas que você deve conseguir responder

- Onde termina a responsabilidade do Prompt Service e começa a do Repository?
- Como provar que uma versão de prompt melhorou sem depender de impressão subjetiva?
- Como impedir que um agente execute uma ferramenta perigosa?
- Como reproduzir uma falha sem armazenar prompt ou resposta sensível?
- Como trocar Vertex AI por Bedrock ou Microsoft Foundry sem reescrever o domínio?
- Como garantir que o laboratório pessoal não contenha propriedade intelectual corporativa?

---

## 12. Definição de sucesso pessoal

Ao concluir, você não precisa “saber toda IA”. Você deve ser capaz de:

- construir integrações com LLMs como software de produção;
- modelar e testar os pontos não determinísticos;
- explicar PromptOps e implementar seu ciclo mínimo;
- diagnosticar falhas de modelo, contrato, ferramenta e persistência;
- transferir sua experiência de SDET para avaliação de IA;
- navegar GCP com confiança e mapear decisões para AWS/Azure;
- separar rigorosamente estudo pessoal de sistemas, dados e equipamentos corporativos.
