import pytest
from pydantic import ValidationError

from ai_agent_platform.firestore_emulator import InvalidEmulatorProjectError
from ai_agent_platform.settings import (
    AppEnv,
    LLMProviderName,
    Settings,
)

_ENV_VARS = (
    "APP_ENV",
    "LLM_PROVIDER",
    "GOOGLE_API_KEY",
    "GEMINI_MODEL",
    "FIRESTORE_EMULATOR_HOST",
    "GOOGLE_CLOUD_PROJECT",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", None)


def test_defaults_are_fail_safe() -> None:
    settings = Settings()
    assert settings.app_env is AppEnv.LOCAL
    assert settings.llm_provider is LLMProviderName.FAKE
    assert settings.google_api_key is None
    assert settings.gemini_model == "gemini-3.6-flash"
    assert settings.firestore_emulator_host is None
    assert settings.google_cloud_project is None


def test_empty_key_is_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "   ")
    assert Settings().google_api_key is None


def test_invalid_app_env_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "prod")
    with pytest.raises(ValidationError):
        Settings()


def test_real_project_with_emulator_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "projeto-real")
    monkeypatch.setenv("GOOGLE_API_KEY", "segredo-de-teste")
    with pytest.raises(InvalidEmulatorProjectError) as exc_info:
        Settings()
    assert "segredo-de-teste" not in str(exc_info.value)


def test_demo_project_with_emulator_is_accepted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "demo-ai-agent-platform")
    assert Settings().google_cloud_project == "demo-ai-agent-platform"
