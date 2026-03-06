from datetime import UTC, datetime
from uuid import uuid4


def _meta(request_id: str | None = None) -> dict:
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "request_id": request_id or str(uuid4()),
    }


def success_response(data: dict | list | str | int | float | None, request_id: str | None = None) -> dict:
    return {"data": data, "meta": _meta(request_id)}


def error_response(
    *,
    code: str,
    detail: str,
    request_id: str | None = None,
    field: str | None = None,
    status_code: int = 400,
) -> tuple[dict, int]:
    payload: dict = {"code": code, "detail": detail}
    if field:
        payload["field"] = field
    return {"error": payload, "meta": _meta(request_id)}, status_code
