from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import ACTIVE_SUBSCRIPTION_DEP, require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.dashboard_service import DashboardService
from app.services.pluggy_service import PluggyService

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"], dependencies=[ACTIVE_SUBSCRIPTION_DEP])
TRADER_USER_DEP = Depends(require_role("trader"))


def get_dashboard_service() -> DashboardService:
    return DashboardService(pluggy_service=PluggyService())


@router.get("/performance")
def get_dashboard_performance(
    request: Request,
    period: Literal["7d", "30d", "90d", "ytd", "all"] = Query(default="30d"),
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_dashboard_service().get_performance(uid=user.uid, period=period)
    return success_response(data, request_id=request_id)


@router.get("/history")
def get_dashboard_history(
    request: Request,
    period: Literal["7d", "30d", "90d", "ytd", "all"] = Query(default="30d"),
    market: str | None = Query(default=None),
    asset: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_dashboard_service().get_history(
        uid=user.uid,
        period=period,
        market=market,
        asset=asset,
        page=page,
        page_size=page_size,
    )
    return success_response(data, request_id=request_id)


@router.get("/accuracy-status")
def get_dashboard_accuracy_status(
    request: Request,
    user: UserContext = TRADER_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_dashboard_service().get_accuracy_status(uid=user.uid)
    return success_response(data, request_id=request_id)
