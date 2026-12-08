from typing import Annotated, cast

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ai_agent_platform.errors import (
    ContractError,
    ProviderAuthenticationError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.schemas.chat import ChatRequest, ChatResponse
from ai_agent_platform.schemas.classify import ClassifyRequest, ClassifyResponse
from ai_agent_platform.schemas.errors import ErrorBody, ErrorResponse
from ai_agent_platform.schemas.extract import ExtractRequest
from ai_agent_platform.services.chat_service import ChatService
from ai_agent_platform.services.classification_service import ClassificationService
from ai_agent_platform.services.extraction_service import ExtractionService

_SCHEMA_FIELDS = frozenset({"message", "text", "labels", "fields"})
_REQUEST_SOURCES = frozenset({"body", "query", "path", "header", "cookie"})


def _safe_loc(location: object) -> list[str]:
    if not isinstance(location, (tuple, list)):
        return []
    parts = [part for part in location if isinstance(part, str)]
    if parts and parts[0] in _REQUEST_SOURCES:
        parts = parts[1:]
    if parts and parts[0] in _SCHEMA_FIELDS:
        return [parts[0]]
    return []


def get_provider(request: Request) -> LLMProvider:
    return cast(LLMProvider, request.app.state.provider)


def get_chat_service(
    llm: Annotated[LLMProvider, Depends(get_provider)],
) -> ChatService:
    return ChatService(llm)


def get_classification_service(
    llm: Annotated[LLMProvider, Depends(get_provider)],
) -> ClassificationService:
    return ClassificationService(llm)


def get_extraction_service(
    llm: Annotated[LLMProvider, Depends(get_provider)],
) -> ExtractionService:
    return ExtractionService(llm)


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

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        detail: list[dict[str, object]] = [
            {
                "loc": _safe_loc(error["loc"]),
                "msg": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.post("/chat")
    def chat(
        payload: ChatRequest,
        service: Annotated[ChatService, Depends(get_chat_service)],
    ) -> ChatResponse:
        return ChatResponse(response=service.reply(payload.message))

    @app.post("/extract", response_model=None)
    def extract(
        payload: ExtractRequest,
        service: Annotated[ExtractionService, Depends(get_extraction_service)],
    ) -> BaseModel:
        fields = {
            str(name): str(field_type) for name, field_type in payload.fields.items()
        }
        return service.extract(payload.text, fields)

    @app.post("/classify")
    def classify(
        payload: ClassifyRequest,
        service: Annotated[ClassificationService, Depends(get_classification_service)],
    ) -> ClassifyResponse:
        return ClassifyResponse(label=service.classify(payload.text, payload.labels))

    return app
