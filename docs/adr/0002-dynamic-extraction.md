# ADR-0002: Extração dinâmica de campos em `POST /extract`

- Status: Aceito (extensão da Semana 1)
- Data: 2026-12-03
- Decisores: usuário; `deepseek-v4-pro` planejou

## Contexto

O usuário pediu que `POST /extract` extraia campos informados pelo cliente, por exemplo `nome`, `idade` e `profissao` de `"João tem 32 anos e trabalha com TI..."`. Um contrato fixo definido no servidor existia de um passo anterior, mas foi explicitamente rejeitado pelo usuário e **removido por completo** — não há modo fixo nem fallback.

## Decisão

`ExtractRequest` exige `fields: dict[str, str]`, mapeando nome do campo → tipo declarado (`string`, `int`, `float`, `bool`, `date`). Limites: de 1 a 3 campos; nomes são identificadores públicos válidos do Python (até 64 caracteres, não palavras reservadas, não iniciando com `_` nem `model_`). Tipos `date` aceitam somente `AAAA-MM-DD`; números Unix são rejeitados antes da conversão do Pydantic.

A resposta é sempre um objeto plano com exatamente as chaves pedidas. A validação usa `pydantic.create_model(..., __config__=ConfigDict(extra="forbid"))` com campos obrigatórios e reaproveita `parse_structured`, mantendo o caminho de `ContractError` → 502 `contract_error` sem ecoar texto, saída ou credencial. A coerção é lax (`"32"` → `32`).

O prompt é montado com template fixo; nomes e tipos entram como dados delimitados, nunca como instruções livres. A geração estruturada passou a ser expressa por `StructuredGenerationProvider.generate_structured`; `LLMProvider` compõe essa porta e a porta textual (`generate`), que continua atendendo `/chat`.

## Opções consideradas

| Opção | Desfecho |
|---|---|
| Contrato fixo no servidor | **Removido** por decisão do usuário |
| `fields: list[str]` | Rejeitado: `idade` voltaria como string `"32"` |
| `fields: dict[str, str]` | **Escolhida**: tipo declarado permite `idade: 32` e tipo inválido é 422 |
| `fields: [{name, type}]` | Mais verbosa; possível evolução futura |

## Consequências

- Mudança quebrável: requests sem `fields` agora retornam 422. Testes, demo offline e README foram atualizados.
- Superfície de entrada maior: nomes viram chaves de modelo dinâmico e trecho do prompt; a validação de identificador e a allowlist de tipos são a barreira.
- `FakeLLMProvider` continua determinístico, mas ganhou `generate_structured` e o parâmetro `structured`; cada teste configura o JSON desejado.
- Listas e objetos aninhados ficam fora. O `response_schema` nativo é usado por `generate_structured`, mas o schema enviado ao Gemini não contém `extra="forbid"` — a API Developer rejeita `additionalProperties`. Chaves extras do modelo são ignoradas; `parse_structured` continua como validação final de campos obrigatórios, tipos, datas e números finitos.

## Referências

- [ADR-0001](0001-llm-provider.md) — abstração do provedor.
- `docs/plano-estudos.md`, Semana 1 — structured output e validação.
