from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from pydantic_settings import SettingsError
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware

from app.api.errors import handle_http_error, handle_validation_error
from app.api.health import router as health_router
from app.api.middleware import UnexpectedErrorMiddleware
from app.core.config import Settings
from app.core.observability import REQUEST_ID_HEADER, RequestObservabilityMiddleware, emit_event


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    emit_event("api_started")
    try:
        yield
    finally:
        emit_event("api_stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        try:
            settings = Settings()
        except ValidationError, SettingsError:
            raise RuntimeError(
                "Invalid BeyondCode configuration. Check the environment and allowed origins."
            ) from None

    show_docs = settings.environment != "production"
    app = FastAPI(
        title="BeyondCode API",
        version="0.1.0",
        description="BeyondCode application API",
        lifespan=lifespan,
        docs_url="/docs" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
        redoc_url=None,
    )
    api = APIRouter(prefix="/api/v1")
    api.include_router(health_router)
    app.include_router(api)
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=("GET",),
        allow_headers=("Authorization", "Content-Type"),
        expose_headers=(REQUEST_ID_HEADER,),
    )
    app.add_middleware(RequestObservabilityMiddleware)
    return app
