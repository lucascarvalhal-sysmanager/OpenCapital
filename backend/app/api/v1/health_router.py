from fastapi import APIRouter, Depends
from app.core.response import success_response
from app.core.redis import check_redis
from app.core.config import settings
from app.api.v1.deps import get_request_id
from sqlmodel import text
from app.core.database import engine
import httpx

router = APIRouter()


@router.get("/health")
async def health_check(request_id: str = Depends(get_request_id)):
    # Check DB
    db_status = "connected"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "disconnected"

    # Check Redis
    redis_status = "connected" if check_redis() else "disconnected"

    # Check Agent Engine
    agent_status = "unreachable"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{settings.agent_engine_url}/health")
            if resp.status_code == 200:
                agent_status = "reachable"
    except Exception:
        agent_status = "unreachable"

    all_ok = (
        db_status == "connected"
        and redis_status == "connected"
        and agent_status == "reachable"
    )
    overall = "healthy" if all_ok else "degraded"

    # Em produção, expor apenas status global; detalhes só em dev/staging
    if settings.environment == "production":
        data = {"status": overall}
    else:
        data = {
            "status": overall,
            "db": db_status,
            "redis": redis_status,
            "agent_engine": agent_status,
        }

    return success_response(data=data, request_id=request_id)
