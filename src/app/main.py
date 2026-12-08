from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.rate_limiter import limiter
from app.infrastructure.database.session import engine
from app.api.v1.chat.router import router as chat_router
from app.api.v1.health.router import router as health_router
from app.core.config import get_settings
from app.api.exception_handlers import (
    handle_llm_authentication,
    handle_llm_provider_unavailable,
    handle_llm_quota,
    handle_llm_rate_limit,
    handle_unexpected_error,
    handle_conversation_not_found,
)
from app.core.exceptions import (
    LLMAuthenticationError,
    LLMProviderUnavailableError,
    LLMQuotaExceededError,
    LLMRateLimitError,
    ConversationNotFoundError,
)
from app.api.middleware import (
    request_context_middleware,
    security_headers_middleware,
    RequestBodySizeLimitMiddleware,
)
from app.core.logging import configure_logging

settings = get_settings()

configure_logging(
    log_level=settings.log_level,
    environment=settings.environment,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    yield

    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    RequestBodySizeLimitMiddleware,
    max_request_body_bytes=settings.max_request_body_bytes,
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.middleware("http")(request_context_middleware)
app.middleware("http")(security_headers_middleware)

app.include_router(health_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")

app.add_exception_handler(LLMRateLimitError, handle_llm_rate_limit)
app.add_exception_handler(LLMAuthenticationError, handle_llm_authentication)
app.add_exception_handler(LLMProviderUnavailableError, handle_llm_provider_unavailable)
app.add_exception_handler(LLMQuotaExceededError, handle_llm_quota)
app.add_exception_handler(Exception, handle_unexpected_error)
app.add_exception_handler(ConversationNotFoundError, handle_conversation_not_found)
