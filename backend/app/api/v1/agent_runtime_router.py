from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.agent import AgentFeedbackPayload, AgentInvokePayload, AgentSessionPayload, AgentSessionTitlePayload
from app.services.agent_service import AgentService

router = APIRouter(prefix="/api/v1/agents", tags=["agent-runtime"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_agent_service() -> AgentService:
    return AgentService()


@router.post("/{agent_id}/invoke")
async def invoke_agent(
    agent_id: str,
    payload: AgentInvokePayload,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = await get_agent_service().invoke_agent(
        agent_id=agent_id,
        user_input=payload.input,
        session_id=payload.session_id,
        request_id=request_id,
        caller_uid=user.uid,
        extra_metadata=payload.metadata,
    )
    return success_response(data, request_id=request_id)


@router.post("/{agent_id}/sessions")
async def create_agent_session(
    agent_id: str,
    payload: AgentSessionPayload,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = await get_agent_service().create_session(
        agent_id=agent_id,
        caller_uid=user.uid,
        user_role=user.role,
        subscription=user.subscription,
        state_overrides=payload.state,
        conversation_purpose=payload.conversation_purpose,
    )
    return success_response(data, request_id=request_id)


@router.get("/{agent_id}/sessions")
async def list_agent_sessions(
    agent_id: str,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = await get_agent_service().list_sessions(
        agent_id=agent_id,
        caller_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.get("/{agent_id}/sessions/{session_id}")
async def get_agent_session(
    agent_id: str,
    session_id: str,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = await get_agent_service().get_session(
        agent_id=agent_id,
        session_id=session_id,
        caller_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.post("/{agent_id}/sessions/{session_id}/generate-title")
def generate_session_title(
    agent_id: str,
    session_id: str,
    payload: AgentSessionTitlePayload,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_agent_service().generate_session_title(
        agent_id=agent_id,
        session_id=session_id,
        caller_uid=user.uid,
        user_message=payload.user_message,
        agent_response=payload.agent_response,
    )
    return success_response(data, request_id=request_id)


@router.delete("/{agent_id}/sessions/{session_id}")
async def delete_agent_session(
    agent_id: str,
    session_id: str,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = await get_agent_service().delete_session(
        agent_id=agent_id,
        session_id=session_id,
        caller_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.post("/{agent_id}/feedback")
def submit_feedback(
    agent_id: str,
    payload: AgentFeedbackPayload,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_agent_service().submit_feedback(
        agent_id=agent_id,
        recommendation_id=payload.recommendation_id,
        rating=payload.rating,
        comment=payload.comment,
        request_id=request_id,
        caller_uid=user.uid,
    )
    return success_response(data, request_id=request_id)
