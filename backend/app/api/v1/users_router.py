from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.api.deps import get_authenticated_user
from app.core.response import success_response
from app.core.security import UserContext
from app.services.data_deletion_service import DataDeletionService
from app.services.data_export_service import DataExportService
from app.services.device_service import DeviceService, generate_fingerprint
from app.services.user_service import UserService

router = APIRouter(prefix="/api/v1/users", tags=["users"])
CURRENT_USER_DEP = Depends(get_authenticated_user)


class TermsConsentRequest(BaseModel):
    terms_accepted: Literal[True]
    lgpd_consent: Literal[True]
    terms_version: str = Field(min_length=1, max_length=64)
    lgpd_consent_version: str = Field(min_length=1, max_length=64)
    consent_source: str = Field(min_length=1, max_length=64)


class AssessmentRequest(BaseModel):
    user_name: str = Field(min_length=1, max_length=120)
    investment_profile: Literal["preservacao", "equilibrado", "crescimento"]
    investment_mode: Literal["curto_prazo", "medio_prazo", "longo_prazo"]
    experience_years: Literal["0_1", "2_5", "6_plus"]
    risk_tolerance_level: Literal["baixo", "medio", "alto"]
    market_knowledge: Literal["basico", "intermediario", "avancado"]
    assessment_version: str = Field(min_length=1, max_length=64)
    assessment_source: str = Field(min_length=1, max_length=64)


def get_user_service() -> UserService:
    return UserService()


def get_data_export_service() -> DataExportService:
    return DataExportService()


def get_data_deletion_service() -> DataDeletionService:
    return DataDeletionService()


def get_device_service() -> DeviceService:
    return DeviceService()


@router.get("/me/onboarding-status")
def get_onboarding_status(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_user_service().get_onboarding_status(uid=user.uid)
    return success_response(data, request_id=request_id)


@router.post("/me/terms-consent")
def post_terms_consent(payload: TermsConsentRequest, request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_user_service().record_terms_consent(
        uid=user.uid,
        terms_version=payload.terms_version,
        lgpd_consent_version=payload.lgpd_consent_version,
        consent_source=payload.consent_source,
        request_id=request_id or user.uid,
    )
    data["next_step"] = "/dashboard" if data.get("assessment_completed") else "/onboarding/assessment"
    return success_response(data, request_id=request_id)


@router.post("/me/assessment")
def post_assessment(payload: AssessmentRequest, request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_user_service().record_assessment(
        uid=user.uid,
        user_name=payload.user_name,
        investment_profile=payload.investment_profile,
        investment_mode=payload.investment_mode,
        experience_years=payload.experience_years,
        risk_tolerance_level=payload.risk_tolerance_level,
        market_knowledge=payload.market_knowledge,
        assessment_version=payload.assessment_version,
        assessment_source=payload.assessment_source,
        request_id=request_id or user.uid,
    )
    data["next_step"] = "/dashboard"
    return success_response(data, request_id=request_id)


@router.get("/me/profile")
def get_profile(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_user_service().get_profile(uid=user.uid)
    return success_response(data, request_id=request_id)


@router.get("/me/data-export")
def get_data_export(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_data_export_service().export_user_data(
        uid=user.uid,
        request_id=request_id or user.uid,
    )
    return success_response(data, request_id=request_id)


@router.post("/me/data-deletion")
def post_data_deletion(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_data_deletion_service().request_deletion(
        uid=user.uid,
        request_id=request_id or user.uid,
    )
    return success_response(data, request_id=request_id)


@router.post("/me/revoke-consent")
def post_revoke_consent(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    data = get_user_service().revoke_lgpd_consent(
        uid=user.uid,
        request_id=request_id or user.uid,
    )
    return success_response(data, request_id=request_id)


# ------------------------------------------------------------------
# Device management
# ------------------------------------------------------------------


@router.get("/me/devices")
def list_devices(request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    service = get_device_service()
    devices = service.list_devices(user.uid)

    # Determine current device fingerprint from cookies/headers
    device_id_cookie = request.cookies.get("device_id")
    user_agent = request.headers.get("user-agent", "")
    current_fp = generate_fingerprint(user_agent, device_id_cookie or "") if device_id_cookie else None

    devices_out = [
        {
            "device_id": d.device_id,
            "device_name": d.device_name,
            "last_seen_at": d.last_seen_at,
            "created_at": d.created_at,
            "is_current": current_fp is not None and d.device_fingerprint == current_fp,
        }
        for d in devices
    ]
    return success_response(
        {"devices": devices_out, "total": len(devices_out), "max_allowed": 2},
        request_id=request_id,
    )


@router.delete("/me/devices/{device_id}")
def revoke_device(device_id: str, request: Request, user: UserContext = CURRENT_USER_DEP):
    request_id = getattr(request.state, "request_id", None)
    service = get_device_service()

    device_id_cookie = request.cookies.get("device_id")
    user_agent = request.headers.get("user-agent", "")
    current_fp = generate_fingerprint(user_agent, device_id_cookie or "") if device_id_cookie else ""

    service.revoke_device(user.uid, device_id, current_fp)
    return success_response(
        {"message": "Dispositivo removido"},
        request_id=request_id,
    )
