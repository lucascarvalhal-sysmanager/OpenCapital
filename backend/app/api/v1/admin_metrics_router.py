from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.admin_alerts_service import AdminAlertsService
from app.services.admin_metrics_service import AdminMetricsService

router = APIRouter(prefix="/api/v1/admin/metrics", tags=["admin-metrics"])
ADMIN_USER_DEP = Depends(require_role("admin"))

VALID_PERIODS = {"7d", "30d", "90d", "ytd"}


def get_metrics_service() -> AdminMetricsService:
    return AdminMetricsService()


def get_alerts_service() -> AdminAlertsService:
    return AdminAlertsService()


@router.get("")
def get_metrics(
    request: Request,
    period: str = Query("30d", description="Period filter: 7d, 30d, 90d, ytd"),
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    resolved_period = period if period in VALID_PERIODS else "30d"
    metrics_service = get_metrics_service()
    alerts_service = get_alerts_service()

    data = metrics_service.get_metrics(period=resolved_period)

    # Evaluate and persist alerts
    alerts = alerts_service.evaluate_alerts(data)
    alerts_service.save_triggered_alerts(alerts)
    data["alerts"] = alerts

    return success_response(data, request_id=request_id)
