import math
import os
import time
from collections.abc import Callable
from typing import Any, Protocol, cast

import httpx
import httpx2
from google.genai import Client, types
from google.genai import errors as genai_errors
from pydantic import BaseModel

from ai_agent_platform.errors import (
    ProviderAuthenticationError,
    ProviderConfigurationError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.structured import parse_structured

_TRANSIENT_ERRORS = (ProviderRateLimitError, ProviderUnavailableError)
DEFAULT_TIMEOUT_MS = 30_000
MAX_ATTEMPTS_LIMIT = 10
MAX_BACKOFF_SECONDS = 60.0
MAX_TIMEOUT_MS = 300_000


def _identity(delay: float) -> float:
    return delay


class _Models(Protocol):
    def generate_content(
        self,
        model: str,
        contents: str,
        config: types.GenerateContentConfig | None = None,
    ) -> Any: ...


class _Client(Protocol):
    @property
    def models(self) -> _Models: ...


def _translate_error(exc: genai_errors.APIError) -> ProviderError:
    if exc.code in (401, 403):
        return ProviderAuthenticationError(
            "Falha de autenticação com o provedor de LLM."
        )
    if exc.code == 429:
        return ProviderRateLimitError("Limite de requisições do provedor excedido.")
    if isinstance(exc, genai_errors.ServerError):
        return ProviderUnavailableError("Provedor de LLM indisponível no momento.")
    if exc.code is not None and exc.code >= 500:
        return ProviderUnavailableError("Provedor de LLM indisponível no momento.")
    return ProviderError("O provedor de LLM rejeitou a requisição.")


def _build_client(api_key: str | None, timeout_ms: int) -> Client:
    try:
        http_options = types.HttpOptions(timeout=timeout_ms)
        if api_key is not None:
            return Client(api_key=api_key, http_options=http_options)
        return Client(http_options=http_options)
    except Exception as exc:
        raise ProviderConfigurationError(
            "Não foi possível configurar o cliente do provedor de LLM."
        ) from exc


class GeminiProvider(LLMProvider):
    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        client: _Client | None = None,
        max_attempts: int = 3,
        backoff_seconds: float = 1.0,
        sleep: Callable[[float], None] = time.sleep,
        timeout_ms: int = DEFAULT_TIMEOUT_MS,
        jitter: Callable[[float], float] = _identity,
    ) -> None:
        if not 1 <= max_attempts <= MAX_ATTEMPTS_LIMIT:
            raise ProviderConfigurationError(
                "max_attempts fora do intervalo permitido."
            )
        if (
            not math.isfinite(backoff_seconds)
            or not 0 <= backoff_seconds <= MAX_BACKOFF_SECONDS
        ):
            raise ProviderConfigurationError(
                "backoff_seconds fora do intervalo permitido."
            )
        if not 1 <= timeout_ms <= MAX_TIMEOUT_MS:
            raise ProviderConfigurationError("timeout_ms fora do intervalo permitido.")
        self._model = model
        resolved_key = (
            api_key if api_key is not None else os.environ.get("GOOGLE_API_KEY")
        )
        self._client = (
            client
            if client is not None
            else cast(_Client, _build_client(resolved_key, timeout_ms))
        )
        self._max_attempts = max_attempts
        self._backoff_seconds = backoff_seconds
        self._sleep = sleep
        self._jitter = jitter

    def _request(self, prompt: str, config: types.GenerateContentConfig | None) -> Any:
        for attempt in range(self._max_attempts):
            try:
                return self._client.models.generate_content(
                    model=self._model,
                    contents=prompt,
                    config=config,
                )
            except genai_errors.APIError as exc:
                error = _translate_error(exc)
                if attempt + 1 < self._max_attempts and isinstance(
                    error, _TRANSIENT_ERRORS
                ):
                    delay = self._backoff_seconds * (2**attempt)
                    self._sleep(self._jitter(delay))
                    continue
                raise error from exc
            except (httpx.TimeoutException, httpx2.TimeoutException) as exc:
                raise ProviderTimeoutError(
                    "O provedor de LLM excedeu o tempo limite da requisição."
                ) from exc
            except Exception as exc:
                raise ProviderError(
                    "Falha de comunicação com o provedor de LLM."
                ) from exc
        raise ProviderError("O provedor de LLM não retornou uma resposta.")

    def generate(self, prompt: str) -> str:
        response = self._request(prompt, None)
        if not response.text:
            raise ProviderError("O provedor de LLM retornou uma resposta vazia.")
        return cast(str, response.text)

    def generate_structured[T: BaseModel](self, prompt: str, schema: type[T]) -> T:
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema,
        )
        response = self._request(prompt, config)
        parsed = getattr(response, "parsed", None)
        if parsed is not None:
            return cast(T, parsed)
        text = getattr(response, "text", None)
        if not text:
            raise ProviderError("O provedor de LLM retornou uma resposta vazia.")
        return parse_structured(cast(str, text), schema)
