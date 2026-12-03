import os

import uvicorn
from fastapi import FastAPI

from ai_agent_platform.main import create_app
from ai_agent_platform.providers.fake_llm_provider import FakeLLMProvider
from ai_agent_platform.providers.gemini import GeminiProvider
from ai_agent_platform.providers.protocols import LLMProvider


def build_app() -> FastAPI:
    api_key = os.environ.get("GOOGLE_API_KEY")
    provider: LLMProvider
    if api_key:
        provider = GeminiProvider(
            model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
            api_key=api_key,
        )
    else:
        provider = FakeLLMProvider()
    return create_app(provider)


app = build_app()


if __name__ == "__main__":
    uvicorn.run("ai_agent_platform.serve:app", reload=True)
