import uuid
import time
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.core.exceptions import AppException
from app.core.response import error_response

logger = structlog.get_logger()


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.time()

        response = await call_next(request)

        duration = time.time() - start_time
        logger.info(
            "request_completed",
            request_id=request_id,
            method=request.method,
            path=str(request.url.path),
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
        )

        response.headers["X-Request-ID"] = request_id
        return response


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except AppException as exc:
            request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
            logger.warning(
                "app_exception",
                code=exc.code,
                detail=exc.detail,
                status_code=exc.status_code,
                request_id=request_id,
            )
            body = error_response(
                code=exc.code, detail=exc.detail, request_id=request_id
            )
            return JSONResponse(
                status_code=exc.status_code,
                content=body.model_dump(mode="json"),
            )
        except Exception as exc:
            request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
            logger.exception(
                "unhandled_exception",
                error=str(exc),
                request_id=request_id,
            )
            body = error_response(
                code="INTERNAL_ERROR",
                detail="An internal error occurred",
                request_id=request_id,
            )
            return JSONResponse(
                status_code=500,
                content=body.model_dump(mode="json"),
            )
