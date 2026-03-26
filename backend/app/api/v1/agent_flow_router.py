from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.agent import AgentFlowRunPayload
from app.services.agent_flow_service import AgentFlowService

router = APIRouter(prefix="/api/v1/agents", tags=["agent-flows"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_agent_flow_service() -> AgentFlowService:
    return AgentFlowService()


@router.post("/{slug}/run")
async def run_agent_flow(
    slug: str,
    payload: AgentFlowRunPayload,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = await get_agent_flow_service().run_flow(
        slug=slug,
        user_input=payload.input,
        user_id=user.uid,
        request_id=request_id,
        image_base64=payload.image_base64,
    )
    return success_response(data, request_id=request_id)
