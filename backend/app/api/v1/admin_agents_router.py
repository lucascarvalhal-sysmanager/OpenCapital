from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.agent import AdminAgentPayload
from app.services.admin_agent_registry_service import AdminAgentRegistryService

router = APIRouter(prefix="/api/v1/admin/agents", tags=["admin-agents"])
ADMIN_USER_DEP = Depends(require_role("admin"))


def get_admin_agent_registry_service() -> AdminAgentRegistryService:
    return AdminAgentRegistryService()


@router.get("")
def list_admin_agents(
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_agent_registry_service().list_agents()
    return success_response(data, request_id=request_id)


@router.get("/{agent_id}")
def get_admin_agent(
    agent_id: str,
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_agent_registry_service().get_agent(agent_id=agent_id)
    return success_response(data, request_id=request_id)


@router.post("")
def create_admin_agent(
    payload: AdminAgentPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_agent_registry_service().create_agent(payload=payload.model_dump(), user_uid=user.uid)
    return success_response(data, request_id=request_id)


@router.patch("/{agent_id}")
def update_admin_agent(
    agent_id: str,
    payload: AdminAgentPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_agent_registry_service().update_agent(
        agent_id=agent_id,
        payload=payload.model_dump(),
        user_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.delete("/{agent_id}", status_code=204)
def delete_admin_agent(
    agent_id: str,
    _: UserContext = ADMIN_USER_DEP,
):
    get_admin_agent_registry_service().delete_agent(agent_id=agent_id)
    return Response(status_code=204)
