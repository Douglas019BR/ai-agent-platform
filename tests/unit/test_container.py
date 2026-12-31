from typing import Any

import pytest

from ai_agent_platform import container
from ai_agent_platform.container import (
    build_llm_provider,
    build_prompt_repository,
    create_app_from_settings,
)
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.gemini import GeminiProvider
from ai_agent_platform.repositories.firestore_prompt_repository import (
    FirestorePromptRepository,
)
from ai_agent_platform.repositories.memory_prompt_repository import (
    InMemoryPromptRepository,
)
from ai_agent_platform.settings import LLMProviderName, Settings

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


def test_build_llm_provider_selects_fake_or_gemini(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert isinstance(build_llm_provider(Settings()), FakeLLMProvider)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GOOGLE_API_KEY", "chave-ficticia")
    settings = Settings()
    assert settings.llm_provider is LLMProviderName.GEMINI
    assert isinstance(build_llm_provider(settings), GeminiProvider)


def test_build_llm_provider_falls_back_to_fake_without_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    assert isinstance(build_llm_provider(Settings()), FakeLLMProvider)


def test_build_prompt_repository_defaults_to_memory() -> None:
    assert isinstance(build_prompt_repository(Settings()), InMemoryPromptRepository)


def test_build_prompt_repository_uses_emulator_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings.model_construct(
        firestore_emulator_host="127.0.0.1:8080",
        google_cloud_project="demo-ai-agent-platform",
    )
    calls: list[tuple[Any, ...]] = []

    class StubClient:
        def collection(self, name: str) -> Any:
            return None

    def stub_client(**kwargs: Any) -> StubClient:
        calls.append(tuple(kwargs.items()))
        return StubClient()

    monkeypatch.setattr(container, "build_emulator_client", stub_client)
    repository = build_prompt_repository(settings)
    assert isinstance(repository, FirestorePromptRepository)
    assert dict(calls[0]) == {
        "project_id": "demo-ai-agent-platform",
        "host": "127.0.0.1:8080",
    }


def test_create_app_from_settings_is_offline() -> None:
    app = create_app_from_settings(Settings())
    assert app.state.provider.__class__ is FakeLLMProvider
    assert app.state.prompt_repository.__class__ is InMemoryPromptRepository
