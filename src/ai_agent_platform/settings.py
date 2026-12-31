from enum import StrEnum
from typing import Any

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ai_agent_platform.firestore_emulator import require_demo_project


class AppEnv(StrEnum):
    LOCAL = "local"
    TEST = "test"


class LLMProviderName(StrEnum):
    FAKE = "fake"
    GEMINI = "gemini"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: AppEnv = AppEnv.LOCAL
    llm_provider: LLMProviderName = LLMProviderName.FAKE
    google_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.6-flash"
    firestore_emulator_host: str | None = None
    google_cloud_project: str | None = None

    @field_validator("google_api_key")
    @classmethod
    def _empty_key_is_none(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and value.get_secret_value().strip() == "":
            return None
        return value

    def model_post_init(self, __context: Any) -> None:
        if self.firestore_emulator_host and self.google_cloud_project:
            require_demo_project(self.google_cloud_project)
