from typing import Annotated, cast

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from ai_agent_platform.classify import build_classify_prompt, parse_classification
from ai_agent_platform.errors import (
    ContractError,
    ProviderAuthenticationError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from ai_agent_platform.extract import build_extract_prompt, parse_extraction
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.schemas.chat import ChatRequest, ChatResponse
from ai_agent_platform.schemas.classify import ClassifyRequest, ClassifyResponse
from ai_agent_platform.schemas.errors import ErrorBody, ErrorResponse
from ai_agent_platform.schemas.extract import ExtractRequest, ExtractResponse


def get_provider(request: Request) -> LLMProvider:
    return cast(LLMProvider, request.app.state.provider)


def _error_type(exc: ProviderError) -> tuple[int, str]:
    if isinstance(exc, ProviderRateLimitError):
        return 429, "rate_limit"
    if isinstance(exc, ProviderAuthenticationError):
        return 502, "authentication"
    if isinstance(exc, ProviderUnavailableError):
        return 503, "unavailable"
    if isinstance(exc, ProviderTimeoutError):
        return 504, "timeout"
    return 502, "provider_error"


def create_app(provider: LLMProvider) -> FastAPI:
    app = FastAPI()
    app.state.provider = provider

    @app.exception_handler(ProviderError)
    async def provider_error_handler(
        request: Request, exc: ProviderError
    ) -> JSONResponse:
        status_code, error_type = _error_type(exc)
        body = ErrorResponse(error=ErrorBody(type=error_type, message=str(exc)))
        return JSONResponse(status_code=status_code, content=body.model_dump())

    @app.exception_handler(ContractError)
    async def contract_error_handler(
        request: Request, exc: ContractError
    ) -> JSONResponse:
        body = ErrorResponse(error=ErrorBody(type="contract_error", message=str(exc)))
        return JSONResponse(status_code=502, content=body.model_dump())

    @app.post("/chat")
    async def chat(
        payload: ChatRequest,
        llm: Annotated[LLMProvider, Depends(get_provider)],
    ) -> ChatResponse:
        return ChatResponse(response=llm.generate(payload.message))

    @app.post("/extract")
    async def extract(
        payload: ExtractRequest,
        llm: Annotated[LLMProvider, Depends(get_provider)],
    ) -> ExtractResponse:
        prompt = build_extract_prompt(payload.text)
        return ExtractResponse(ticket=parse_extraction(llm.generate(prompt)))

    @app.post("/classify")
    async def classify(
        payload: ClassifyRequest,
        llm: Annotated[LLMProvider, Depends(get_provider)],
    ) -> ClassifyResponse:
        prompt = build_classify_prompt(payload.text, payload.labels)
        label = parse_classification(llm.generate(prompt), payload.labels)
        return ClassifyResponse(label=label)

    return app
