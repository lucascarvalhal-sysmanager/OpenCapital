from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_current_user, require_role
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.password_reset import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ValidateTokenRequest,
)
from app.services.password_reset_service import PasswordResetService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
CURRENT_USER_DEP = Depends(get_current_user)
ADMIN_USER_DEP = Depends(require_role("admin"))


def _get_reset_service() -> PasswordResetService:
    return PasswordResetService()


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


# ------------------------------------------------------------------
# Public endpoints — password reset (no auth required)
# ------------------------------------------------------------------


@router.post("/forgot-password")
def forgot_password(request: Request, body: ForgotPasswordRequest):
    request_id = getattr(request.state, "request_id", None)
    _get_reset_service().request_reset(body.email)
    return success_response(
        {"message": "Se o email estiver cadastrado, voce recebera um link de reset."},
        request_id=request_id,
    )


@router.post("/validate-reset-token")
def validate_reset_token(request: Request, body: ValidateTokenRequest):
    request_id = getattr(request.state, "request_id", None)
    result = _get_reset_service().validate_token(body.token)
    return success_response(result, request_id=request_id)


@router.post("/reset-password")
def reset_password(request: Request, body: ResetPasswordRequest):
    request_id = getattr(request.state, "request_id", None)
    _get_reset_service().reset_password(body.token, body.new_password)
    return success_response(
        {"message": "Senha atualizada com sucesso."},
        request_id=request_id,
    )
