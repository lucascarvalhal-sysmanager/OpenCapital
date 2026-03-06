from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_current_user, require_role
from app.core.response import success_response
from app.core.security import UserContext

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
CURRENT_USER_DEP = Depends(get_current_user)
ADMIN_USER_DEP = Depends(require_role("admin"))


@router.get("/me")
def get_me(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    return success_response(
        {
            "uid": user.uid,
            "email": user.email,
            "role": user.role,
            "subscription": user.subscription,
            "must_change_password": user.must_change_password,
        },
        request_id=request_id,
    )


@router.get("/admin-only")
def admin_only(request: Request, _: UserContext = ADMIN_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    return success_response({"ok": True}, request_id=request_id)


@router.post("/sensitive-action")
def sensitive_action(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    return success_response({"processed_by": user.uid}, request_id=request_id)
