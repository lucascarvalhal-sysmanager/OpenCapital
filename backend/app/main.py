import structlog
from fastapi import FastAPI, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from app.api.v1.admin_agents_router import router as admin_agents_router
from app.api.v1.admin_alerts_router import router as admin_alerts_router
from app.api.v1.admin_audit_logs_router import router as admin_audit_logs_router
from app.api.v1.admin_education_router import router as admin_education_router
from app.api.v1.admin_gamification_router import router as admin_gamification_router
from app.api.v1.admin_metrics_router import router as admin_metrics_router
from app.api.v1.admin_products_router import router as admin_products_router
from app.api.v1.admin_users_router import router as admin_users_router
from app.api.v1.agent_flow_router import router as agent_flow_router
from app.api.v1.agent_runtime_router import router as agent_runtime_router
from app.api.v1.agents_router import router as agents_router
from app.api.v1.agents_ws_router import router as agents_ws_router
from app.api.v1.auth_router import router as auth_router
from app.api.v1.checkout_products_router import router as checkout_products_router
from app.api.v1.checkout_router import router as checkout_router
from app.api.v1.dashboard_router import router as dashboard_router
from app.api.v1.education_router import router as education_router
from app.api.v1.flow_results_router import router as flow_results_router
from app.api.v1.futures_signals_router import router as futures_signals_router
from app.api.v1.gamification_router import router as gamification_router
from app.api.v1.health_router import router as health_router
from app.api.v1.news_router import router as news_router
from app.api.v1.pluggy_router import router as pluggy_router
from app.api.v1.signals_router import router as signals_router
from app.api.v1.users_router import router as users_router
from app.api.v1.webhooks_router import router as webhooks_router
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.middleware import RequestContextMiddleware, setup_logging
from app.core.rate_limit import RateLimitMiddleware
from app.core.response import error_response

settings = get_settings()
setup_logging(settings.log_level)
logger = structlog.get_logger("app")

app = FastAPI(title=settings.app_name)

allow_origins = [settings.frontend_url, settings.checkout_url]
if settings.app_env.lower() == "production" and "*" in allow_origins:
    raise RuntimeError("CORS wildcard is forbidden in production")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(RateLimitMiddleware, settings=settings)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/v1"):
        csrf_exempt = ("/api/v1/webhooks", "/api/v1/checkout", "/api/v1/signals")
        if not any(request.url.path.startswith(p) for p in csrf_exempt):
            origin = request.headers.get("Origin")
            if origin not in (settings.frontend_url, settings.checkout_url):
                request_id = getattr(request.state, "request_id", None)
                body, status_code = error_response(
                    code="CSRF_FAILED",
                    detail="Invalid or missing Origin header",
                    request_id=request_id,
                    status_code=403,
                )
                return JSONResponse(content=body, status_code=status_code)

            if request.headers.get("cookie") and not request.headers.get("X-CSRF-Token"):
                request_id = getattr(request.state, "request_id", None)
                body, status_code = error_response(
                    code="CSRF_FAILED",
                    detail="Missing X-CSRF-Token header",
                    request_id=request_id,
                    status_code=403,
                )
                return JSONResponse(content=body, status_code=status_code)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response


@app.exception_handler(AppException)
async def app_exception_handler(request: Request | WebSocket, exc: AppException):
    request_id = getattr(request.state, "request_id", None)
    method = getattr(request, "method", "WEBSOCKET")
    logger.warning(
        "app_exception",
        request_id=request_id,
        code=exc.code,
        detail=exc.detail,
        status_code=exc.status_code,
        path=str(request.url.path),
        method=method,
    )
    body, status_code = error_response(
        code=exc.code,
        detail=exc.detail,
        field=exc.field,
        request_id=request_id,
        status_code=exc.status_code,
    )
    return JSONResponse(content=body, status_code=status_code)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None)
    logger.exception(
        "unhandled_exception",
        request_id=request_id,
        path=str(request.url.path),
        method=request.method,
    )
    body, status_code = error_response(
        code="INTERNAL_SERVER_ERROR",
        detail="Unexpected server error",
        request_id=request_id,
        status_code=500,
    )
    origin = request.headers.get("Origin", "")
    headers = {}
    if origin in allow_origins:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(content=body, status_code=status_code, headers=headers)


if settings.app_env.lower() != "production":
    @app.get("/api/v1/error-test")
    async def error_test(_: Request):
        raise AppException(code="TEST_ERROR", detail="Controlled error", status_code=400)


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(agents_router)
app.include_router(agent_runtime_router)
app.include_router(agent_flow_router)
app.include_router(flow_results_router)
app.include_router(agents_ws_router)
app.include_router(dashboard_router)
app.include_router(education_router)
app.include_router(admin_education_router)
app.include_router(admin_agents_router)
app.include_router(admin_products_router)
app.include_router(checkout_products_router)
app.include_router(admin_audit_logs_router)
app.include_router(gamification_router)
app.include_router(admin_gamification_router)
app.include_router(admin_metrics_router)
app.include_router(admin_alerts_router)
app.include_router(admin_users_router)
app.include_router(news_router)
app.include_router(pluggy_router)
app.include_router(futures_signals_router)
app.include_router(signals_router)
app.include_router(checkout_router)
app.include_router(webhooks_router)
