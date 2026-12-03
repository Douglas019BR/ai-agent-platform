🚀 Semana 1, Dia 1: Primeira integração com LLM

Objetivo: construir uma aplicação Python capaz de se comunicar com um LLM, mantendo a integração desacoplada da lógica de negócio.

Tempo estimado: 1h30.

1. Stack inicial

Vamos utilizar:

Tecnologia	Finalidade
Python 3.12+	Linguagem
FastAPI	API REST
Pydantic	Validação
Google Gen AI SDK	Comunicação com Gemini
pytest	Testes
uv	Gerenciamento de dependências

Por que Gemini?

Você já conhece GCP e, inicialmente, quero que concentre seus esforços nos conceitos de engenharia de IA, não na configuração de infraestrutura.

Mais adiante, vamos adicionar suporte a outros provedores, incluindo Azure.

Documentação: https://googleapis.github.io/python-genai/.

2. Primeiro desafio: estrutura do projeto

Crie um repositório chamado:

ai-agent-platform

Inicialize o projeto:

Shell
mkdir ai-agent-platform
cd ai-agent-platform
 
uv init --package

Adicione as dependências:

Shell
uv add fastapi uvicorn google-genai pydantic
uv add --dev pytest httpx

Organize o código inicialmente assim:

Plain Text
ai-agent-platform/
├── src/
│ └── ai_agent_platform/
│ ├── __init__.py
│ ├── main.py
│ ├── providers/
│ │ ├── __init__.py
│ │ └── gemini.py
│ └── schemas/
│ ├── __init__.py
│ └── chat.py
├── tests/
├── .env.example
├── pyproject.toml
└── README.md

Não precisamos implementar Repository ou Service Layer agora. Vamos introduzir essas abstrações quando houver uma necessidade concreta.

3. Segundo desafio: integração com Gemini

Sua primeira tarefa é implementar uma classe:

Python
class GeminiProvider:
...

Ela deverá disponibilizar um método:

Python
def generate(
self,
prompt: str
) -> str:
...
Requisitos
Utilizar o SDK oficial google-genai.
Receber o modelo como parâmetro de configuração.
Não armazenar a API key diretamente no código.
Implementar tratamento de erros.
Retornar somente o texto gerado.
Não utilizar LangChain ou outros frameworks de agentes.
Critérios de aceite

Você deve conseguir executar algo conceitualmente equivalente a:

Python
provider = GeminiProvider(
model="MODELO_ESCOLHIDO"
)
 
response = provider.generate(
"Explique o conceito de dependency injection."
)
 
print(response)

O nome do modelo deve ser um identificador válido e disponível na sua conta.

Dica: investigue genai.Client() e client.models.generate_content().

Não vou entregar a implementação ainda. Quero que você explore o SDK.

4. Terceiro desafio: API REST

Implemente:

POST /chat

Request
JSON
{
"message": "Explique o que é RAG."
}
Response
JSON
{
"response": "RAG é uma arquitetura..."
}

Utilize Pydantic para definir os contratos de entrada e saída.

Critérios de aceite
Uma mensagem válida retorna HTTP 200.
Uma mensagem vazia retorna HTTP 422.
A chave de API não aparece na resposta nem nos logs.
Falhas de comunicação com o provedor são tratadas adequadamente.
5. Quarto desafio: testes

Aqui quero aproveitar sua experiência como SDET.

Crie testes para:

Teste 1: requisição válida

Verifique que a API retorna o contrato esperado.

Teste 2: entrada inválida

Envie uma mensagem vazia e verifique o HTTP 422.

Teste 3: falha do provedor

Simule uma falha na integração com o Gemini.

Verifique que sua aplicação retorna um erro controlado, sem expor informações sensíveis.

Restrição importante: os testes unitários não devem realizar chamadas reais ao Gemini.

6. O que não implementar ainda

Evite antecipar funcionalidades das próximas semanas:

Firestore.
Prompt Registry.
Agentes.
RAG.
LangChain.
Observabilidade distribuída.
Autenticação de usuários.
Deploy em cloud.

Vamos evoluir a arquitetura gradualmente.

7. Sua primeira decisão de engenharia

Antes de começar, quero que pense em uma questão:

Onde deve ficar a responsabilidade pelo tratamento de erros do provedor?

Por exemplo, imagine que o Gemini retorne um erro de rate limit.

Você tem duas opções:

A. A classe GeminiProvider captura o erro e retorna uma mensagem amigável.

B. A classe GeminiProvider converte o erro do SDK em uma exceção própria da aplicação, e a camada HTTP decide como responder ao cliente.

Minha recomendação é a opção B, porque evita acoplar a integração com o modelo às regras de apresentação da API.

Mas quero que você compreenda e implemente essa separação.

✅ Sua missão agora

Comece implementando apenas:

Estrutura do projeto.
GeminiProvider.
Um script simples que faça uma chamada real ao Gemini.

Ainda não precisa implementar o FastAPI.

Quando terminar, compartilhe sua implementação do GeminiProvider.

Vou fazer um code review considerando:

Design.
Tratamento de erros.
Segurança.
Testabilidade.
Boas práticas de engenharia de IA.

Depois avançamos para a API REST.

A meta não é simplesmente fazer o Gemini responder. É construir uma integração que você teria confiança de manter em um sistema de produção.
