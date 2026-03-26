from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.gamification_service import GamificationService

router = APIRouter(prefix="/api/v1/gamification", tags=["gamification"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
TRADER_USER_DEP = Depends(require_role("trader", "admin"))


def get_gamification_service() -> GamificationService:
    return GamificationService()


@router.get("/me")
def get_gamification_profile(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().get_profile(user_id=user.uid)
    return success_response(data, request_id=request_id)


@router.get("/me/xp-events")
def list_xp_events(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
    page_size: int = Query(20, ge=1, le=50),
    start_after: str | None = Query(None),
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().list_xp_events(
        user_id=user.uid,
        page_size=page_size,
        start_after=start_after,
    )
    return success_response(data, request_id=request_id)


@router.post("/check-streak")
def check_streak(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().check_streak(user_id=user.uid)
    return success_response(data, request_id=request_id)


@router.get("/missions")
def list_missions(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
    type: str | None = Query(None, pattern=r"^(daily|weekly)$"),
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().list_missions(
        mission_type=type,
        user_id=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.post("/missions/{mission_id}/complete")
def complete_mission(
    mission_id: str,
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().complete_mission(
        user_id=user.uid,
        mission_id=mission_id,
    )
    return success_response(data, request_id=request_id)


@router.get("/leaderboard")
def get_leaderboard(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
    period: str = Query("weekly", pattern=r"^weekly$"),
):
    request_id = getattr(request.state, "request_id", None)
    data = get_gamification_service().get_leaderboard(
        period_type=period,
        user_id=user.uid,
    )
    return success_response(data, request_id=request_id)
