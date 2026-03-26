from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.agent_registry_service import AgentRegistryService

router = APIRouter(prefix="/api/v1/agents", tags=["agents"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_agent_registry_service() -> AgentRegistryService:
    return AgentRegistryService()


@router.get("")
def list_agents(
    request: Request,
    _: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_agent_registry_service().list_agents()
    return success_response(data, request_id=request_id)


@router.get("/{slug}")
def get_agent_by_slug(
    slug: str,
    request: Request,
    _: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_agent_registry_service().get_agent_by_slug(slug=slug)
    return success_response(data, request_id=request_id)
