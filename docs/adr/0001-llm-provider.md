# ADR-0001: Escolha e abstração do provedor de LLM

- Status: Aceito (Semana 1)
- Data: 2026-12-03
- Decisores: estudante; `deepseek-v4-pro` planeja, usuário decide

## Contexto

A Semana 1 exige uma integração tipada, testável e observável com um LLM, desacoplada do SDK por `Protocol`. O timeout é síncrono nesta semana; `asyncio` e cancelamento cooperativo ficam para a Semana 2+. GCP é a trilha principal (familiaridade e Firestore futuro); AWS e Azure entram como mapeamentos de arquitetura, não como implementações completas.

## Decisão

Implementar `LLMProvider` com um único método `generate(prompt: str) -> str`. Duas implementações: `GeminiProvider` (google-genai, chave por variável de ambiente) e `FakeLLMProvider` determinístico para testes offline. O provedor é escolhido no composition root (`create_app(provider)`); domínio, schemas e rotas não importam SDK de nuvem.

## Opções consideradas (comparação)

| Critério | Vertex AI / Gemini | Amazon Bedrock | Microsoft Foundry / Azure OpenAI |
|---|---|---|---|
| Autenticação | Gemini API: `GOOGLE_API_KEY`; Vertex AI: Application Default Credentials (OAuth 2.0, service account), `project` + `location` | AWS IAM + SigV4 (roles, STS/assume role) | Microsoft Entra ID (RBAC) ou API key; `azure_endpoint` + `api_version` |
| SDK / cliente | `google-genai` → `genai.Client` | `boto3` → `bedrock-runtime` | `openai` → `AzureOpenAI` (ou Azure AI Inference SDK) |
| Chamada | `client.models.generate_content(model=..., contents=...)` | `bedrock_runtime.converse(modelId=..., messages=..., inferenceConfig=...)` | `client.chat.completions.create(model=<deployment>, messages=..., response_format=...)` |
| Structured output | `response_schema` / `response_mime_type` | `toolConfig` + JSON | `response_format={"type": "json_object"}` / JSON schema |
| Erro / rate limit | `google.genai.errors.APIError` (401/403/429/5xx) | `ClientError` / `ThrottlingException` | erros da API `openai` (401/429/5xx) |
| Status no projeto | **Implementado** | Ponte conceitual | Ponte conceitual |

## O que está implementado vs. ponte conceitual

Implementado (Gemini): timeout via `HttpOptions` (ms), retry apenas para 429/5xx com backoff exponencial, tradução de erros do SDK para exceções de domínio, resposta vazia tratada e structured output por JSON no prompt validado com Pydantic.

Ponte conceitual (Bedrock e Foundry): se implementados no futuro, devem apenas satisfazer `LLMProvider` e ser escolhidos no composition root; domínio e rotas não mudam. Nenhum dos dois é codificado nesta semana.

## Consequências

- Trocar de provedor não reescreve domínio nem contratos HTTP.
- Diferenças de structured output entre provedores são absorvidas pela validação Pydantic na aplicação.
- Chave de API nunca fica no código; a configuração de produção permanece fora do repositório.
- Risco conhecido: o timeout síncrono depende do backend HTTP do SDK (`httpx` ou `httpx2`); ambos são tratados em `GeminiProvider`.

## Referências

- Documentação pública listada em `docs/plano-estudos.md`, seção 9.
- <https://googleapis.github.io/python-genai/>
- <https://cloud.google.com/vertex-ai/generative-ai/docs>
- <https://docs.aws.amazon.com/bedrock/>
- <https://learn.microsoft.com/azure/ai-foundry/>
