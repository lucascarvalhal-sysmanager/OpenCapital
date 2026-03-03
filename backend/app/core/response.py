import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from app.schemas.common import ApiResponse, Meta, ErrorDetail


def success_response(data: Any, request_id: Optional[str] = None) -> ApiResponse:
    return ApiResponse(
        data=data,
        meta=Meta(
            timestamp=datetime.now(timezone.utc),
            request_id=request_id or str(uuid.uuid4()),
        ),
    )


def error_response(
    code: str,
    detail: str,
    field: Optional[str] = None,
    request_id: Optional[str] = None,
) -> ApiResponse:
    return ApiResponse(
        error=ErrorDetail(code=code, detail=detail, field=field),
        meta=Meta(
            timestamp=datetime.now(timezone.utc),
            request_id=request_id or str(uuid.uuid4()),
        ),
    )
