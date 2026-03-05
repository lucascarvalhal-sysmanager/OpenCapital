from contextlib import asynccontextmanager
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.middleware import RequestIdMiddleware, ErrorHandlerMiddleware
from app.core.database import init_db
from app.api.v1.health_router import router as health_router
from app.api.v1.webhooks_router import router as webhooks_router
from app.api.v1.auth_router import router as auth_router
from app.api.v1.realtime_router import router as realtime_router

# Configure structlog
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer() if settings.debug else structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(0),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Custom middleware
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(RequestIdMiddleware)

# CORS deve ser o middleware mais externo para anexar headers
# inclusive em respostas de erro (401/403/500).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health_router, prefix="/api/v1")
app.include_router(webhooks_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(realtime_router, prefix="/api/v1")
