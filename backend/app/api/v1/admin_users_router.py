from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.admin_users import UpdateRolePayload, UpdateStatusPayload
from app.services.admin_users_service import AdminUsersService

router = APIRouter(prefix="/api/v1/admin/users", tags=["admin-users"])
ADMIN_USER_DEP = Depends(require_role("admin"))


def get_admin_users_service() -> AdminUsersService:
    return AdminUsersService()


@router.get("")
def list_users(
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: str | None = Query(None),
    level: str | None = Query(None),
    status: str | None = Query(None),
    search: str | None = Query(None),
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_users_service().list_users(
        page=page,
        page_size=page_size,
        role=role,
        level=level,
        status=status,
        search=search,
    )
    return success_response(data, request_id=request_id)


@router.get("/{uid}")
def get_user(
    uid: str,
    request: Request,
    _: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_users_service().get_user(uid)
    return success_response(data, request_id=request_id)


@router.patch("/{uid}/role")
def update_user_role(
    uid: str,
    payload: UpdateRolePayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_users_service().update_user_role(
        uid=uid,
        new_role=payload.role,
        admin_uid=user.uid,
    )
    return success_response(data, request_id=request_id)


@router.patch("/{uid}/status")
def update_user_status(
    uid: str,
    payload: UpdateStatusPayload,
    request: Request,
    user: UserContext = ADMIN_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    data = get_admin_users_service().toggle_user_status(
        uid=uid,
        is_active=payload.is_active,
        admin_uid=user.uid,
    )
    return success_response(data, request_id=request_id)
