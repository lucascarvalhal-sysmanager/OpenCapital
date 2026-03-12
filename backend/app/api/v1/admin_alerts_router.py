from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.admin_alerts import AlertConfigPayload
from app.services.admin_alerts_service import AdminAlertsService

router = APIRouter(prefix="/api/v1/admin/alerts", tags=["admin-alerts"])
ADMIN_USER_DEP = Depends(require_role("admin"))


def get_alerts_service() -> AdminAlertsService:
    return AdminAlertsService()


@router.get("")
def list_alerts(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    status: str = Query("all", description="Filter: active, acknowledged, all"),
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_alerts_service()
    data = service.list_alerts(page=page, page_size=page_size, status_filter=status)
    return success_response(data, request_id=request_id)


@router.patch("/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: str,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_alerts_service()
    result = service.acknowledge_alert(alert_id, admin_uid=user.uid)
    if result is None:
        from app.core.exceptions import AppException

        raise AppException(code="ALERT_NOT_FOUND", detail="Alerta nao encontrado", status_code=404)
    return success_response(result, request_id=request_id)


@router.get("/config")
def get_alert_config(
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_alerts_service()
    thresholds = service.get_thresholds()
    return success_response({"thresholds": thresholds}, request_id=request_id)


@router.put("/config")
def update_alert_config(
    payload: AlertConfigPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_alerts_service()
    thresholds = service.update_thresholds(
        {k: v.model_dump() for k, v in payload.thresholds.items()}
    )
    return success_response({"thresholds": thresholds}, request_id=request_id)


@router.get("/count")
def get_active_alert_count(
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_alerts_service()
    count = service.count_active_alerts()
    return success_response({"active_count": count}, request_id=request_id)
