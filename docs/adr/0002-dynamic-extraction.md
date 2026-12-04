# ADR-0002: Extração dinâmica de campos em `POST /extract`

- Status: Aceito (extensão da Semana 1)
- Data: 2026-12-03
- Decisores: usuário; `deepseek-v4-pro` planejou

## Contexto

O `POST /extract` da Semana 1 usa um contrato fixo de ticket (`title`, `priority`, `deadline`, `tags`) definido no servidor. O usuário pediu que o cliente possa informar quais campos deseja extrair de um texto, por exemplo `nome`, `idade` e `profissao` de `"João tem 32 anos e trabalha com TI..."`.

## Decisão

A request passa a aceitar `fields: dict[str, str]`, mapeando nome do campo → tipo declarado (`string`, `int`, `float`, `bool`, `date`). Limites: de 1 a 3 campos e nomes que sejam identificadores públicos válidos do Python (até 64 caracteres, não palavras reservadas, não iniciando com `_` nem com `model_`). Nomes com `_` são tratados pelo Pydantic como atributos privados e por isso são rejeitados na entrada. Tipos e nomes fora desses limites geram 422.

A resposta é sempre plana: com `fields`, um objeto com exatamente as chaves pedidas; sem `fields`, o ticket antigo sem o envelope `ticket`. A coercão é lax (`"32"` → `32`) para bater com o exemplo do usuário.

A validação usa `pydantic.create_model(..., __config__=ConfigDict(extra="forbid"))`, com todos os campos obrigatórios. Chave faltante, extra ou tipo errado caem no mesmo `ContractError` → 502 `contract_error` já existente, sem ecoar texto, saída bruta nem credencial.

O prompt é montado com template fixo; nomes e tipos dos campos entram como dados delimitados, nunca como instruções livres. A porta `LLMProvider.generate(prompt: str) -> str` permanece inalterada.

## Opções consideradas

| Opção | Trade-off |
|---|---|
| `fields: list[str]` | Fiel ao exemplo do usuário, mas `idade` voltaria como string `"32"` |
| `fields: dict[str, str]` (**escolhida**) | Tipo declarado permite `idade: 32`; tipo inválido vira 422 automaticamente |
| `fields: [{name, type}]` | Ordem explícita e extensível, porém mais verbosa |

Para a resposta, manter dois formatos (`{ticket}` e plano) foi rejeitado pelo usuário em favor de **sempre plano**, unificando o contrato.

## Consequências

- Mudança quebrável na resposta do modo sem `fields`: `_PAYLOAD` agora volta direto, sem `"ticket"`. Testes, demo offline e README foram atualizados.
- Superfície de entrada maior: nomes de campos viram chaves de modelo dinâmico e trecho do prompt. A validação de identificador e a allowlist de tipos são a barreira.
- `FakeLLMProvider` continua determinístico e intocado; os testes configuram a resposta JSON desejada por chamada.
- Listas, objetos aninhados e `response_schema` nativo do provedor ficam de fora — a garantia continua sendo validação após o fato.

## Referências

- [ADR-0001](0001-llm-provider.md) — abstração do provedor.
- `docs/plano-estudos.md`, Semana 1 — structured output e validação.
