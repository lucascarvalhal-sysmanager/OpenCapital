import logging
import time
from uuid import uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

SENSITIVE_HEADERS = {
    "authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "x-auth-token",
    "x-amz-security-token",
    "x-hotmart-hottok",
}


def setup_logging(level: str = "INFO") -> None:
    processors = [
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, level.upper(), logging.INFO)),
        cache_logger_on_first_use=True,
    )


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        request_id = request.headers.get("X-Request-Id", str(uuid4()))
        request.state.request_id = request_id

        logger = structlog.get_logger("api").bind(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            client_ip=(request.client.host if request.client else "unknown"),
        )

        def _is_sensitive_header(header_name: str) -> bool:
            normalized = header_name.lower()
            if normalized in SENSITIVE_HEADERS:
                return True
            return "token" in normalized or "secret" in normalized or normalized.endswith("-key")

        sanitized_headers = {
            key: ("***" if _is_sensitive_header(key) else value)
            for key, value in request.headers.items()
        }
        logger.info("request_started", headers=sanitized_headers)

        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info("request_finished", status_code=response.status_code, latency_ms=elapsed_ms)

        return response
