from typing import Any


class ProviderError(Exception):
    pass


class ProviderAuthenticationError(ProviderError):
    pass


class ProviderRateLimitError(ProviderError):
    pass


class ProviderUnavailableError(ProviderError):
    pass


class ProviderTimeoutError(ProviderError):
    pass


class ProviderConfigurationError(Exception):
    pass


class ContractError(Exception):
    pass


class PromptRepositoryError(Exception):
    pass


class RepositoryUnavailableError(PromptRepositoryError):
    pass


class RepositoryTimeoutError(PromptRepositoryError):
    pass


class RepositoryPermissionError(PromptRepositoryError):
    pass


class PromptInputValidationError(Exception):
    def __init__(self, errors: list[dict[str, Any]]) -> None:
        super().__init__("Entrada inválida.")
        self.errors = errors
