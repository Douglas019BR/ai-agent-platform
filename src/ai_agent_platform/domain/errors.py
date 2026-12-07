from uuid import UUID


class PromptNotFoundError(Exception):
    def __init__(self, prompt_id: UUID) -> None:
        super().__init__(f"Prompt '{prompt_id}' não encontrado.")
        self.prompt_id = prompt_id
