from fastapi import FastAPI

from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.firestore_emulator import build_emulator_client
from ai_agent_platform.main import create_app
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.gemini import GeminiProvider
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.repositories.firestore_prompt_repository import (
    FirestorePromptRepository,
)
from ai_agent_platform.repositories.memory_prompt_repository import (
    InMemoryPromptRepository,
)
from ai_agent_platform.settings import LLMProviderName, Settings


def build_llm_provider(settings: Settings) -> LLMProvider:
    if (
        settings.llm_provider is LLMProviderName.GEMINI
        and settings.google_api_key is not None
    ):
        return GeminiProvider(
            model=settings.gemini_model,
            api_key=(
                settings.google_api_key.get_secret_value()
                if settings.google_api_key is not None
                else None
            ),
        )
    return FakeLLMProvider()


def build_prompt_repository(settings: Settings) -> PromptRepository:
    if not settings.firestore_emulator_host:
        return InMemoryPromptRepository()
    client = build_emulator_client(
        project_id=settings.google_cloud_project,
        host=settings.firestore_emulator_host,
    )
    return FirestorePromptRepository(client)


def create_app_from_settings(settings: Settings) -> FastAPI:
    return create_app(build_llm_provider(settings), build_prompt_repository(settings))
