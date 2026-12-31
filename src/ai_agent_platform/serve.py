import uvicorn
from fastapi import FastAPI

from ai_agent_platform.container import create_app_from_settings
from ai_agent_platform.settings import Settings


def build_app() -> FastAPI:
    return create_app_from_settings(Settings())


app = build_app()


if __name__ == "__main__":
    uvicorn.run("ai_agent_platform.serve:app", reload=True)
