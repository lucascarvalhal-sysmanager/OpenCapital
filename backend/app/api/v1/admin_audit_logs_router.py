from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.services.admin_audit_logs_service import AdminAuditLogsService

router = APIRouter(prefix="/api/v1/admin/audit-logs", tags=["admin-audit-logs"])
ADMIN_USER_DEP = Depends(require_role("admin"))


def get_admin_audit_logs_service() -> AdminAuditLogsService:
    return AdminAuditLogsService()


@router.get("/metrics")
def get_audit_logs_metrics(
    request: Request,
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    agent_slug: str | None = Query(default=None),
    _: UserContext = ADMIN_USER_DEP,
):
    request_ctx_id = getattr(request.state, "request_id", None)
    data = get_admin_audit_logs_service().get_metrics(
        date_from=date_from,
        date_to=date_to,
        agent_slug=agent_slug,
    )
    return success_response(data, request_id=request_ctx_id)


@router.get("/top-assets")
def get_top_assets(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    _: UserContext = ADMIN_USER_DEP,
):
    request_ctx_id = getattr(request.state, "request_id", None)
    data = get_admin_audit_logs_service().get_top_assets(limit=limit)
    return success_response(data, request_id=request_ctx_id)


@router.get("/accuracy")
def get_audit_logs_accuracy(
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_ctx_id = getattr(request.state, "request_id", None)
    data = get_admin_audit_logs_service().get_accuracy()
    return success_response(data, request_id=request_ctx_id)


@router.get("")
def list_admin_audit_logs(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    agent_id: str | None = Query(default=None),
    agent_slug: str | None = Query(default=None),
    user_id: str | None = Query(default=None),
    request_id_filter: str | None = Query(default=None, alias="request_id"),
    action: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    _: UserContext = ADMIN_USER_DEP,
):
    request_ctx_id = getattr(request.state, "request_id", None)
    data = get_admin_audit_logs_service().list_logs(
        page=page,
        page_size=page_size,
        agent_id=agent_id,
        agent_slug=agent_slug,
        user_id=user_id,
        request_id=request_id_filter,
        action=action,
        date_from=date_from,
        date_to=date_to,
    )
    return success_response(data, request_id=request_ctx_id)
