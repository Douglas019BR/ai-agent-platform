from typing import Annotated, cast
from uuid import UUID

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ai_agent_platform.domain.errors import (
    DuplicatePromptNameError,
    PromptNotFoundError,
)
from ai_agent_platform.domain.models.prompt import Prompt
from ai_agent_platform.domain.protocols import PromptRepository
from ai_agent_platform.errors import (
    ContractError,
    PromptInputValidationError,
    PromptRepositoryError,
    ProviderAuthenticationError,
    ProviderError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    RepositoryPermissionError,
    RepositoryTimeoutError,
    RepositoryUnavailableError,
)
from ai_agent_platform.providers.protocols import LLMProvider
from ai_agent_platform.repositories.memory_prompt_repository import (
    InMemoryPromptRepository,
)
from ai_agent_platform.schemas.chat import ChatRequest, ChatResponse
from ai_agent_platform.schemas.classify import ClassifyRequest, ClassifyResponse
from ai_agent_platform.schemas.errors import ErrorBody, ErrorResponse
from ai_agent_platform.schemas.extract import ExtractRequest
from ai_agent_platform.schemas.prompt import PromptCreateRequest, PromptResponse
from ai_agent_platform.services.chat_service import ChatService
from ai_agent_platform.services.classification_service import ClassificationService
from ai_agent_platform.services.extraction_service import ExtractionService
from ai_agent_platform.services.prompt_service import PromptService

_SCHEMA_FIELDS = frozenset(
    {"message", "text", "labels", "fields", "name", "content", "prompt_id"}
)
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


def get_prompt_repository(request: Request) -> PromptRepository:
    return cast(PromptRepository, request.app.state.prompt_repository)


def get_prompt_service(
    repository: Annotated[PromptRepository, Depends(get_prompt_repository)],
) -> PromptService:
    return PromptService(repository)


def _prompt_response(prompt: Prompt) -> PromptResponse:
    return PromptResponse(
        id=prompt.id,
        name=prompt.name,
        content=prompt.content,
        deleted_at=prompt.deleted_at,
    )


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


def _repository_error_type(exc: PromptRepositoryError) -> tuple[int, str]:
    if isinstance(exc, RepositoryUnavailableError):
        return 503, "repository_unavailable"
    if isinstance(exc, RepositoryTimeoutError):
        return 504, "repository_timeout"
    if isinstance(exc, RepositoryPermissionError):
        return 502, "repository_permission"
    return 502, "repository_error"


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


def create_app(
    provider: LLMProvider,
    prompt_repository: PromptRepository | None = None,
) -> FastAPI:
    app = FastAPI()
    app.state.provider = provider
    app.state.prompt_repository = prompt_repository or InMemoryPromptRepository()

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

    @app.exception_handler(PromptRepositoryError)
    async def repository_error_handler(
        request: Request, exc: PromptRepositoryError
    ) -> JSONResponse:
        status_code, error_type = _repository_error_type(exc)
        body = ErrorResponse(error=ErrorBody(type=error_type, message=str(exc)))
        return JSONResponse(status_code=status_code, content=body.model_dump())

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

    @app.exception_handler(PromptInputValidationError)
    async def prompt_input_validation_error_handler(
        request: Request, exc: PromptInputValidationError
    ) -> JSONResponse:
        detail: list[dict[str, object]] = [
            {
                "loc": _safe_loc(error["loc"]),
                "msg": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.exception_handler(PromptNotFoundError)
    async def prompt_not_found_handler(
        request: Request, exc: PromptNotFoundError
    ) -> JSONResponse:
        body = ErrorResponse(error=ErrorBody(type="prompt_not_found", message=str(exc)))
        return JSONResponse(status_code=404, content=body.model_dump())

    @app.exception_handler(DuplicatePromptNameError)
    async def duplicate_prompt_name_handler(
        request: Request, exc: DuplicatePromptNameError
    ) -> JSONResponse:
        body = ErrorResponse(
            error=ErrorBody(type="duplicate_prompt_name", message=str(exc))
        )
        return JSONResponse(status_code=409, content=body.model_dump())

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

    @app.post("/prompts", status_code=201, response_model=PromptResponse)
    def create_prompt(
        payload: PromptCreateRequest,
        service: Annotated[PromptService, Depends(get_prompt_service)],
    ) -> PromptResponse:
        return _prompt_response(service.create(payload.name, payload.content))

    @app.get("/prompts", response_model=list[PromptResponse])
    def list_prompts(
        service: Annotated[PromptService, Depends(get_prompt_service)],
    ) -> list[PromptResponse]:
        return [_prompt_response(prompt) for prompt in service.list()]

    @app.get("/prompts/{prompt_id}", response_model=PromptResponse)
    def get_prompt(
        prompt_id: UUID,
        service: Annotated[PromptService, Depends(get_prompt_service)],
    ) -> PromptResponse:
        return _prompt_response(service.get(prompt_id))

    @app.put("/prompts/{prompt_id}", response_model=PromptResponse)
    def update_prompt(
        prompt_id: UUID,
        payload: PromptCreateRequest,
        service: Annotated[PromptService, Depends(get_prompt_service)],
    ) -> PromptResponse:
        return _prompt_response(
            service.update(prompt_id, payload.name, payload.content)
        )

    @app.delete("/prompts/{prompt_id}", status_code=204)
    def delete_prompt(
        prompt_id: UUID,
        service: Annotated[PromptService, Depends(get_prompt_service)],
    ) -> None:
        service.delete(prompt_id)

    return app
