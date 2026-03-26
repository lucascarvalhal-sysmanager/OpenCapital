from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.agent import FlowFeedbackPayload
from app.services.flow_result_service import FlowResultService

router = APIRouter(prefix="/api/v1/agents", tags=["flow-results"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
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


@router.post("/{slug}/results/{result_id}/feedback")
def submit_flow_feedback(
    slug: str,
    result_id: str,
    payload: FlowFeedbackPayload,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    result = get_flow_result_service().submit_feedback(
        result_id=result_id,
        user_id=user.uid,
        outcome=payload.outcome,
        rating=payload.rating,
        comment=payload.comment,
    )

    if result.get("error") == "not_found":
        raise AppException(
            code="RESULT_NOT_FOUND",
            detail="Resultado nao encontrado",
            status_code=404,
        )

    if result.get("error") == "already_submitted":
        raise AppException(
            code="FEEDBACK_ALREADY_SUBMITTED",
            detail="Feedback ja foi submetido para este resultado",
            status_code=409,
        )

    return success_response(result, request_id=request_id)
