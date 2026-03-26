from __future__ import annotations

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import Settings
from app.core.response import error_response
from app.core.security import extract_bearer_token, verify_access_token


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, settings: Settings) -> None:
        super().__init__(app)
        self.settings = settings
        self._ip_hits: dict[str, deque[float]] = defaultdict(deque)
        self._user_hits: dict[str, deque[float]] = defaultdict(deque)

    def _register_hit(self, bucket: dict[str, deque[float]], key: str, max_hits: int, now: float) -> bool:
        window_start = now - self.settings.rate_limit_window_seconds
        entries = bucket[key]
        while entries and entries[0] < window_start:
            entries.popleft()
        entries.append(now)
        return len(entries) > max_hits

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api/v1/auth"):
            return await call_next(request)

        # 2FA endpoints have their own rate limiting in VerificationCodeService
        exempt_paths = {"/api/v1/auth/verify-code", "/api/v1/auth/resend-code", "/api/v1/auth/verify-login"}
        if path in exempt_paths:
            return await call_next(request)

        now = time.monotonic()
        client_ip = request.client.host if request.client else "unknown"
        if self._register_hit(self._ip_hits, client_ip, self.settings.rate_limit_max_requests_ip, now):
            body, status_code = error_response(
                code="RATE_LIMITED",
                detail="Too many requests from this IP",
                request_id=getattr(request.state, "request_id", None),
                status_code=429,
            )
            return JSONResponse(content=body, status_code=status_code)

        authorization = request.headers.get("Authorization")
        if authorization:
            try:
                token = extract_bearer_token(authorization)
                user = verify_access_token(token)
                if self._register_hit(self._user_hits, user.uid, self.settings.rate_limit_max_requests_user, now):
                    body, status_code = error_response(
                        code="RATE_LIMITED",
                        detail="Too many requests for this user",
                        request_id=getattr(request.state, "request_id", None),
                        status_code=429,
                    )
                    return JSONResponse(content=body, status_code=status_code)
            except Exception:
                # Auth failures are handled by route dependencies.
                pass

        return await call_next(request)
