from typing import Any, cast

import httpx
import httpx2
import pytest
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel

from ai_agent_platform.errors import (
    ContractError,
    ProviderAuthenticationError,
    ProviderConfigurationError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from ai_agent_platform.providers.gemini import DEFAULT_TIMEOUT_MS, GeminiProvider
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.schemas.classify import ClassifyResponse


class FakeModels:
    def __init__(
        self,
        error: Exception | None = None,
        text: str | None = "resposta fake",
        parsed: BaseModel | None = None,
    ) -> None:
        self._error = error
        self._text = text
        self._parsed = parsed
        self.configs: list[types.GenerateContentConfig | None] = []

    def generate_content(
        self,
        model: str,
        contents: str,
        config: types.GenerateContentConfig | None = None,
    ) -> Any:
        self.configs.append(config)
        if self._error is not None:
            raise self._error
        return type("FakeResponse", (), {"text": self._text, "parsed": self._parsed})()


class FakeClient:
    def __init__(
        self,
        error: Exception | None = None,
        text: str | None = "resposta fake",
        parsed: BaseModel | None = None,
    ) -> None:
        self.models = FakeModels(error, text, parsed)


class RetryModels:
    def __init__(self, errors: list[Exception], text: str = "ok") -> None:
        self._errors = errors
        self._text = text
        self.configs: list[types.GenerateContentConfig | None] = []

    def generate_content(
        self,
        model: str,
        contents: str,
        config: types.GenerateContentConfig | None = None,
    ) -> Any:
        self.configs.append(config)
        if self._errors:
            raise self._errors.pop(0)
        return type("FakeResponse", (), {"text": self._text, "parsed": None})()


class RetryClient:
    def __init__(self, errors: list[Exception], text: str = "ok") -> None:
        self.models = RetryModels(errors, text)


def test_generate_returns_only_text() -> None:
    provider = GeminiProvider(model="gemini-3.6-flash", client=FakeClient())
    assert provider.generate("Explique DI") == "resposta fake"


def test_gemini_provider_satisfies_llm_protocol() -> None:
    provider: LLMProvider = GeminiProvider(model="m", client=FakeClient())
    assert provider.generate("oi") == "resposta fake"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (429, ProviderRateLimitError),
        (401, ProviderAuthenticationError),
        (403, ProviderAuthenticationError),
        (503, ProviderUnavailableError),
        (400, ProviderError),
    ],
)
def test_sdk_errors_are_translated(code: int, expected: type[ProviderError]) -> None:
    error = genai_errors.APIError(code, {"message": "erro"})
    provider = GeminiProvider(model="m", client=FakeClient(error=error), max_attempts=1)
    with pytest.raises(expected):
        provider.generate("oi")


def test_api_error_without_code_is_translated() -> None:
    error = genai_errors.APIError(cast(int, None), {})
    provider = GeminiProvider(model="m", client=FakeClient(error=error), max_attempts=1)
    with pytest.raises(ProviderError):
        provider.generate("oi")


@pytest.mark.parametrize("text", [None, ""])
def test_empty_response_is_translated(text: str | None) -> None:
    provider = GeminiProvider(model="m", client=FakeClient(text=text), max_attempts=1)
    with pytest.raises(ProviderError, match="vazia"):
        provider.generate("oi")


def test_retries_transient_error_then_succeeds() -> None:
    sleeps: list[float] = []
    error = genai_errors.APIError(429, {"message": "erro"})
    provider = GeminiProvider(
        model="m",
        client=RetryClient([error, error]),
        sleep=sleeps.append,
    )
    assert provider.generate("oi") == "ok"
    assert sleeps == [1.0, 2.0]


def test_does_not_retry_authentication_error() -> None:
    sleeps: list[float] = []
    error = genai_errors.APIError(401, {"message": "erro"})
    provider = GeminiProvider(
        model="m",
        client=RetryClient([error]),
        sleep=sleeps.append,
    )
    with pytest.raises(ProviderAuthenticationError):
        provider.generate("oi")
    assert sleeps == []


@pytest.mark.parametrize(
    ("code", "expected"),
    [(503, ProviderUnavailableError), (429, ProviderRateLimitError)],
)
def test_gives_up_after_max_attempts(code: int, expected: type[ProviderError]) -> None:
    sleeps: list[float] = []
    error = genai_errors.APIError(code, {"message": "erro"})
    provider = GeminiProvider(
        model="m",
        client=RetryClient([error, error, error]),
        max_attempts=3,
        sleep=sleeps.append,
    )
    with pytest.raises(expected):
        provider.generate("oi")
    assert sleeps == [1.0, 2.0]


def test_timeout_is_translated() -> None:
    provider = GeminiProvider(
        model="m",
        client=FakeClient(error=httpx.ReadTimeout("read timed out")),
        max_attempts=1,
    )
    with pytest.raises(ProviderTimeoutError, match="tempo limite"):
        provider.generate("oi")


def test_timeout_is_not_retried() -> None:
    sleeps: list[float] = []
    provider = GeminiProvider(
        model="m",
        client=RetryClient([httpx.ReadTimeout("read timed out")]),
        max_attempts=3,
        sleep=sleeps.append,
    )
    with pytest.raises(ProviderTimeoutError):
        provider.generate("oi")
    assert sleeps == []


def test_build_client_sets_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    class RecordingClient:
        def __init__(self, **kwargs: Any) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("ai_agent_platform.providers.gemini.Client", RecordingClient)

    GeminiProvider(model="m", timeout_ms=5_000)

    options = captured["http_options"]
    assert isinstance(options, types.HttpOptions)
    assert options.timeout == 5_000


def test_build_client_default_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    class RecordingClient:
        def __init__(self, **kwargs: Any) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("ai_agent_platform.providers.gemini.Client", RecordingClient)

    GeminiProvider(model="m")

    options = captured["http_options"]
    assert isinstance(options, types.HttpOptions)
    assert options.timeout == DEFAULT_TIMEOUT_MS


def test_httpx2_timeout_is_translated() -> None:
    provider = GeminiProvider(
        model="m",
        client=FakeClient(error=httpx2.ReadTimeout("read timed out")),
        max_attempts=1,
    )
    with pytest.raises(ProviderTimeoutError, match="tempo limite"):
        provider.generate("oi")


@pytest.mark.parametrize(
    "error",
    [
        httpx2.ConnectTimeout("connect timed out"),
        httpx2.WriteTimeout("write timed out"),
    ],
)
def test_other_httpx2_timeouts_are_translated(
    error: httpx2.TimeoutException,
) -> None:
    provider = GeminiProvider(
        model="m",
        client=FakeClient(error=error),
        max_attempts=1,
    )
    with pytest.raises(ProviderTimeoutError):
        provider.generate("oi")


def test_generic_exception_is_translated_without_echoing_detail() -> None:
    provider = GeminiProvider(
        model="m",
        client=FakeClient(error=RuntimeError("detalhe_interno_sensivel")),
        max_attempts=1,
    )
    with pytest.raises(ProviderError, match="Falha de comunicação") as exc_info:
        provider.generate("oi")
    assert "detalhe_interno_sensivel" not in str(exc_info.value)


def test_generate_structured_uses_parsed_response() -> None:
    parsed = ClassifyResponse(label="bug")
    client = FakeClient(parsed=parsed)
    result = GeminiProvider(model="m", client=client).generate_structured(
        "oi", ClassifyResponse
    )
    assert result == parsed
    config = client.models.configs[0]
    assert config is not None
    assert config.response_mime_type == "application/json"
    assert config.response_schema is ClassifyResponse


def test_generate_structured_falls_back_to_text() -> None:
    client = FakeClient(text='{"label": "bug"}')
    result = GeminiProvider(model="m", client=client).generate_structured(
        "oi", ClassifyResponse
    )
    assert result == ClassifyResponse(label="bug")


def test_generate_structured_rejects_invalid_contract() -> None:
    client = FakeClient(text='{"label": 123}')
    with pytest.raises(ContractError):
        GeminiProvider(model="m", client=client).generate_structured(
            "oi", ClassifyResponse
        )


def test_generate_structured_accepts_llm_protocol() -> None:
    provider: LLMProvider = GeminiProvider(
        model="m", client=FakeClient(parsed=ClassifyResponse(label="bug"))
    )
    assert provider.generate_structured("oi", ClassifyResponse).label == "bug"


@pytest.mark.parametrize("max_attempts", [0, -1, 11])
def test_invalid_max_attempts_is_rejected(max_attempts: int) -> None:
    with pytest.raises(ProviderConfigurationError):
        GeminiProvider(model="m", client=FakeClient(), max_attempts=max_attempts)


@pytest.mark.parametrize("backoff", [-1.0, float("nan"), float("inf"), 61.0])
def test_invalid_backoff_is_rejected(backoff: float) -> None:
    with pytest.raises(ProviderConfigurationError):
        GeminiProvider(model="m", client=FakeClient(), backoff_seconds=backoff)


@pytest.mark.parametrize("timeout_ms", [0, -1, 300_001])
def test_invalid_timeout_is_rejected(timeout_ms: int) -> None:
    with pytest.raises(ProviderConfigurationError):
        GeminiProvider(model="m", client=FakeClient(), timeout_ms=timeout_ms)


def test_boundary_config_values_are_accepted() -> None:
    provider = GeminiProvider(
        model="m",
        client=FakeClient(),
        max_attempts=1,
        backoff_seconds=0.0,
        timeout_ms=1,
    )
    assert provider.generate("oi") == "resposta fake"


def test_jitter_is_applied_to_backoff() -> None:
    sleeps: list[float] = []
    delays: list[float] = []

    def jitter(delay: float) -> float:
        delays.append(delay)
        return delay / 2

    error = genai_errors.APIError(503, {"message": "erro"})
    provider = GeminiProvider(
        model="m",
        client=RetryClient([error, error, error]),
        jitter=jitter,
        sleep=sleeps.append,
    )
    with pytest.raises(ProviderUnavailableError):
        provider.generate("oi")
    assert delays == [1.0, 2.0]
    assert sleeps == [0.5, 1.0]


def test_configuration_error_is_not_provider_error() -> None:
    assert not issubclass(ProviderConfigurationError, ProviderError)


def test_client_build_failure_is_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class BrokenClient:
        def __init__(self, **kwargs: Any) -> None:
            raise RuntimeError("falha interna")

    monkeypatch.setattr("ai_agent_platform.providers.gemini.Client", BrokenClient)
    with pytest.raises(ProviderConfigurationError):
        GeminiProvider(model="m", api_key="chave-ficticia")
