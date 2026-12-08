from uuid import UUID


class PromptNotFoundError(Exception):
    def __init__(self, prompt_id: UUID) -> None:
        super().__init__(f"Prompt '{prompt_id}' não encontrado.")
        self.prompt_id = prompt_id


class DuplicatePromptNameError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(f"Já existe um prompt ativo com o nome '{name}'.")
        self.name = name
