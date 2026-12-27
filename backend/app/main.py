from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from pydantic_settings import SettingsError
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware

from app.api.assistant import router as assistant_router
from app.api.core import router as core_router
from app.api.errors import handle_application_error, handle_http_error, handle_validation_error
from app.api.health import router as health_router
from app.api.memory import router as memory_router
from app.api.middleware import UnexpectedErrorMiddleware
from app.api.profiles import router as profile_router
from app.api.search import router as search_router
from app.api.telegram import router as telegram_router
from app.core.auth import SupabaseAuth
from app.core.config import Settings
from app.core.errors import ApplicationError
from app.core.observability import REQUEST_ID_HEADER, RequestObservabilityMiddleware, emit_event
from app.db.session import Database


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = cast(Settings, app.state.settings)
    database = Database(settings.database_url.get_secret_value()) if settings.database_url else None
    app.state.database = database
    emit_event("api_started")
    try:
        yield
    finally:
        if database is not None:
            database.engine.dispose()
        app.state.database = None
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
    api.include_router(profile_router)
    api.include_router(core_router)
    api.include_router(assistant_router)
    api.include_router(memory_router)
    api.include_router(search_router)
    api.include_router(telegram_router)
    app.include_router(api)
    app.state.settings = settings
    app.state.database = None
    app.state.auth = SupabaseAuth(settings.supabase_url) if settings.supabase_url else None
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(ApplicationError, handle_application_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=("GET", "POST", "PATCH", "DELETE"),
        allow_headers=("Authorization", "Content-Type", "Idempotency-Key"),
        expose_headers=(REQUEST_ID_HEADER,),
    )
    app.add_middleware(RequestObservabilityMiddleware)
    return app
