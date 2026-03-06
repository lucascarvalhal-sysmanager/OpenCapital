from fastapi import APIRouter, Request

from app.core.response import success_response
from app.schemas.common import HealthResponse

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> dict:
    request_id = getattr(request.state, "request_id", None)
    return success_response({"status": "ok"}, request_id=request_id)
