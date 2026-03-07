from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from app.api.deps import get_authenticated_user
from app.core.response import success_response
from app.core.security import UserContext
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
    experience_level: Literal["experiencia_zero", "alguma_experiencia", "experiente"]
    financial_knowledge: Literal["baixo", "medio", "alto"]
    risk_tolerance: Literal["conservador", "moderado", "agressivo"]
    assessment_version: str = Field(min_length=1, max_length=64)
    assessment_source: str = Field(min_length=1, max_length=64)


def get_user_service() -> UserService:
    return UserService()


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
        experience_level=payload.experience_level,
        financial_knowledge=payload.financial_knowledge,
        risk_tolerance=payload.risk_tolerance,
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
