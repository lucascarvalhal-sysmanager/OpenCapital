from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_authenticated_user, get_current_user, require_role
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.schemas.device import DeviceCheckRequest
from app.schemas.password_reset import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ValidateTokenRequest,
)
from app.schemas.verification_code import ResendCodeRequest, VerifyCodeRequest
from app.services.device_service import DeviceService
from app.services.password_reset_service import PasswordResetService
from app.services.verification_code_service import VerificationCodeService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
CURRENT_USER_DEP = Depends(get_current_user)
ADMIN_USER_DEP = Depends(require_role("admin"))
AUTHENTICATED_USER_DEP = Depends(get_authenticated_user)


def _get_reset_service() -> PasswordResetService:
    return PasswordResetService()


def _get_verification_service() -> VerificationCodeService:
    return VerificationCodeService()


def _get_device_service() -> DeviceService:
    return DeviceService()


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def _mask_email(email: str) -> str:
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked = local[0] + "***"
    else:
        masked = local[0] + "***" + local[-1]
    return f"{masked}@{domain}"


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


# ------------------------------------------------------------------
# 2FA verification endpoints
# ------------------------------------------------------------------


@router.post("/verify-login")
def verify_login(request: Request, user: UserContext = AUTHENTICATED_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    service = _get_verification_service()
    code_id = service.create_and_send_code(user.uid, user.email or "")
    return success_response(
        {
            "code_sent": True,
            "email": _mask_email(user.email or ""),
            "code_id": code_id,
        },
        request_id=request_id,
    )


@router.post("/verify-code")
def verify_code(request: Request, body: VerifyCodeRequest):
    request_id = getattr(request.state, "request_id", None)
    service = _get_verification_service()
    result = service.verify_code(body.code_id, body.code)
    return success_response(result, request_id=request_id)


@router.post("/resend-code")
def resend_code(request: Request, body: ResendCodeRequest):
    request_id = getattr(request.state, "request_id", None)
    service = _get_verification_service()
    new_code_id = service.resend_code(body.code_id, body.method, body.phone)
    return success_response(
        {"code_sent": True, "code_id": new_code_id},
        request_id=request_id,
    )


# ------------------------------------------------------------------
# Device management endpoints
# ------------------------------------------------------------------


@router.post("/verify-device")
def verify_device(request: Request, body: DeviceCheckRequest, user: UserContext = AUTHENTICATED_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    service = _get_device_service()
    ip_address = _get_client_ip(request)
    result = service.check_device(
        user_id=user.uid,
        device_id=body.device_id,
        user_agent=body.user_agent,
        ip_address=ip_address,
        user_email=user.email,
    )
    if result.status == "blocked":
        raise AppException(
            code="DEVICE_LIMIT_REACHED",
            detail=result.message or "Limite de dispositivos atingido",
            status_code=403,
        )

    device_out = None
    if result.device:
        device_out = {
            "device_id": result.device.device_id,
            "device_name": result.device.device_name,
        }
    return success_response(
        {"status": result.status, "device": device_out},
        request_id=request_id,
    )
