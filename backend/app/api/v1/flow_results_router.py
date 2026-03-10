from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.flow_result_service import FlowResultService

router = APIRouter(prefix="/api/v1/agents", tags=["flow-results"])
TRADER_USER_DEP = Depends(require_role("trader", "admin"))


def get_flow_result_service() -> FlowResultService:
    return FlowResultService()


@router.get("/{slug}/results")
def list_flow_results(
    slug: str,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
):
    request_id = getattr(request.state, "request_id", None)
    data = get_flow_result_service().list_results(
        user_id=user.uid,
        agent_slug=slug,
        page=page,
        page_size=page_size,
    )
    return success_response(data, request_id=request_id)
