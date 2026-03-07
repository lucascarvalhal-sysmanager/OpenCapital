from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.agent_registry_service import AgentRegistryService

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_agent_registry_service() -> AgentRegistryService:
    return AgentRegistryService()


@router.get("")
def list_agents(
    request: Request,
    market: str | None = Query(default=None),
    type: str | None = Query(default=None),
    _: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_agent_registry_service().list_agents(market=market, agent_type=type)
    return success_response(data, request_id=request_id)


@router.get("/{agent_id}")
def get_agent(
    agent_id: str,
    request: Request,
    _: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_agent_registry_service().get_agent(agent_id=agent_id)
    return success_response(data, request_id=request_id)
