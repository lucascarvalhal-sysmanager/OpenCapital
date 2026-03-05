from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlmodel import Session

from app.api.v1.deps import (
    get_current_user,
    get_request_id,
    require_roles,
    require_assessment_completed,
    require_terms_accepted,
    validate_csrf,
)
from app.core.database import get_session
from app.core.exceptions import AppException, UnauthorizedException
from app.core.response import success_response
from app.core.config import settings
from app.models.user import User
from app.services.auth_service import (
    accept_terms,
    authenticate_user,
    get_privacy_export_download,
    get_privacy_status,
    get_assessment_state,
    get_trader_dashboard_performance,
    get_session_status,
    request_account_deletion,
    request_data_export,
    revoke_refresh_token,
    rotate_refresh_token,
    submit_assessment,
)
from app.services.operations_service import export_operations_csv, list_operations
from app.services.agents_service import get_agent_by_name, list_agents
from app.services.agent_sessions_service import (
    build_user_investor_state,
    create_local_agent_session,
    get_local_agent_session,
    touch_local_agent_session,
)
import structlog
from app.services.trader_progress_service import get_trader_progress
from app.services.agent_engine_service import (
    AgentEngineUnavailableError,
    CircuitOpenError,
    create_agent_session,
    invoke_agent,
)

router = APIRouter()
logger = structlog.get_logger()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=256)


class AcceptTermsRequest(BaseModel):
    model_config = {"populate_by_name": True}
    accepted_terms: bool = Field(alias="acceptedTerms")
    accepted_privacy: bool = Field(alias="acceptedPrivacy")


class AssessmentSubmitRequest(BaseModel):
    model_config = {"populate_by_name": True}
    experience_years: int = Field(alias="experienceYears", ge=0, le=50)
    market_knowledge: int = Field(alias="marketKnowledge", ge=1, le=5)
    risk_tolerance: int = Field(alias="riskTolerance", ge=1, le=5)


class DashboardPerformanceQuery(BaseModel):
    period: str = Field(default="30d")


class TraderOperationsQuery(BaseModel):
    model_config = {"populate_by_name": True}
    start_date: str | None = Field(default=None, alias="startDate")
    end_date: str | None = Field(default=None, alias="endDate")
    asset: str | None = None
    market: str | None = None
    result: str | None = None
    sort_by: str = Field(default="date", alias="sortBy")
    sort_order: str = Field(default="desc", alias="sortOrder")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100, alias="pageSize")


class TraderProgressResponse(BaseModel):
    user_id: int = Field(alias="userId")
    current_rank: str = Field(alias="currentRank")
    xp_total: int = Field(alias="xpTotal")
    next_rank: str | None = Field(default=None, alias="nextRank")
    next_rank_xp: int = Field(alias="nextRankXp")
    xp_to_next_rank: int = Field(alias="xpToNextRank")
    progress_percent: int = Field(alias="progressPercent")


class AgentRegistryItemResponse(BaseModel):
    id: int
    name: str
    description: str
    status: str
    action_label: str = Field(alias="actionLabel")
    markets: list[str]


class AgentInvokeRequest(BaseModel):
    model_config = {"populate_by_name": True}
    agent_name: str = Field(alias="agentName", min_length=2, max_length=120)
    input_data: dict = Field(default_factory=dict, alias="inputData")
    session_id: str | None = Field(default=None, alias="sessionId", max_length=128)


class AgentStartSessionRequest(BaseModel):
    model_config = {"populate_by_name": True}
    agent_name: str = Field(alias="agentName", min_length=2, max_length=120)


def _is_stream_query_endpoint(url: str | None) -> bool:
    return bool(url and url.strip().endswith(":streamQuery"))


def _parse_date_boundary(value: str | None, *, end_of_day: bool = False) -> datetime | None:
    if value is None:
        return None
    parsed = datetime.strptime(value, "%Y-%m-%d")
    parsed_time = time.max if end_of_day else time.min
    return datetime.combine(parsed.date(), parsed_time, tzinfo=timezone.utc)


def _set_auth_cookies(
    response: Response, refresh_token: str, csrf_token: str, ws_access_token: str
) -> None:
    cookie_domain = settings.cookie_domain.strip() or None
    secure_cookie = settings.environment == "production"
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=secure_cookie,
        domain=cookie_domain,
        max_age=7 * 24 * 60 * 60,
    )
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=secure_cookie,
        domain=cookie_domain,
        max_age=7 * 24 * 60 * 60,
    )
    response.set_cookie(
        key="ws_access_token",
        value=ws_access_token,
        httponly=True,
        samesite="lax",
        secure=secure_cookie,
        domain=cookie_domain,
        max_age=7 * 24 * 60 * 60,
    )


@router.post("/auth/login")
def login(
    payload: LoginRequest,
    response: Response,
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    ip_address = request.client.host if request.client else "unknown"
    result = authenticate_user(
        session=session,
        email=payload.email,
        password=payload.password,
        request_id=request_id,
        ip_address=ip_address,
    )
    if result.get("error_code") == "RATE_LIMITED":
        raise AppException("RATE_LIMITED", "Too many login attempts", status_code=429)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid credentials")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )

    _set_auth_cookies(
        response=response,
        refresh_token=result["refresh_token"],
        csrf_token=result["csrf_token"],
        ws_access_token=result["access_token"],
    )
    return success_response(
        data={
            "accessToken": result["access_token"],
            "role": result["role"],
            "userId": result["user_id"],
            "requiresTermsAcceptance": result["requires_terms_acceptance"],
            "requiresAssessment": result["requires_assessment"],
        },
        request_id=request_id,
    )


@router.post("/auth/refresh")
def refresh(
    request: Request,
    response: Response,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    validate_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = rotate_refresh_token(session, refresh_token=refresh_token, request_id=request_id)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    _set_auth_cookies(
        response=response,
        refresh_token=result["refresh_token"],
        csrf_token=result["csrf_token"],
        ws_access_token=result["access_token"],
    )
    return success_response(
        data={
            "accessToken": result["access_token"],
            "requiresTermsAcceptance": result["requires_terms_acceptance"],
            "requiresAssessment": result["requires_assessment"],
            "role": result["role"],
            "userId": result["user_id"],
        },
        request_id=request_id,
    )


@router.post("/auth/logout")
def logout(
    request: Request,
    response: Response,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    validate_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    revoke_refresh_token(session, refresh_token=refresh_token, request_id=request_id)
    cookie_domain = settings.cookie_domain.strip() or None
    response.delete_cookie("refresh_token", domain=cookie_domain)
    response.delete_cookie("csrf_token", domain=cookie_domain)
    response.delete_cookie("ws_access_token", domain=cookie_domain)
    return success_response(data={"status": "logged_out"}, request_id=request_id)


@router.get("/auth/session-status")
def session_status(
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = get_session_status(session, refresh_token=refresh_token, request_id=request_id)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    return success_response(
        data={
            "userId": result["user_id"],
            "role": result["role"],
            "requiresTermsAcceptance": result["requires_terms_acceptance"],
            "requiresAssessment": result["requires_assessment"],
        },
        request_id=request_id,
    )


@router.post("/auth/terms/accept")
def accept_terms_consent(
    payload: AcceptTermsRequest,
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    validate_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = accept_terms(
        session=session,
        refresh_token=refresh_token,
        accepted_terms=payload.accepted_terms,
        accepted_privacy=payload.accepted_privacy,
        request_id=request_id,
    )
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    if result.get("error_code") == "TERMS_VALIDATION_ERROR":
        raise AppException(
            code="TERMS_VALIDATION_ERROR",
            detail="Both terms and privacy consent must be accepted",
            status_code=400,
        )
    return success_response(
        data={
            "status": result["status"],
            "requiresTermsAcceptance": result["requires_terms_acceptance"],
        },
        request_id=request_id,
    )


@router.get("/auth/me")
def me(current_user: User = Depends(get_current_user), request_id: str = Depends(get_request_id)):
    return success_response(
        data={"id": current_user.id, "email": current_user.email, "role": current_user.role},
        request_id=request_id,
    )


@router.get("/auth/assessment")
def assessment_state(
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = get_assessment_state(session, refresh_token=refresh_token, request_id=request_id)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    return success_response(
        data={
            "level": result["level"],
            "modePreference": result["mode_preference"],
            "educationContentLevel": result["education_content_level"],
            "completedAt": result["completed_at"],
            "requiresAssessment": result["requires_assessment"],
        },
        request_id=request_id,
    )


@router.post("/auth/assessment/submit")
def assessment_submit(
    payload: AssessmentSubmitRequest,
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    validate_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = submit_assessment(
        session=session,
        refresh_token=refresh_token,
        experience_years=payload.experience_years,
        market_knowledge=payload.market_knowledge,
        risk_tolerance=payload.risk_tolerance,
        request_id=request_id,
    )
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    if result.get("error_code") == "TERMS_ACCEPTANCE_REQUIRED":
        raise AppException(
            code="TERMS_ACCEPTANCE_REQUIRED",
            detail="Terms acceptance is required before assessment",
            status_code=403,
        )
    if result.get("error_code") == "ASSESSMENT_INVALID_PAYLOAD":
        raise AppException(
            code="ASSESSMENT_INVALID_PAYLOAD",
            detail="Assessment payload is invalid",
            status_code=400,
        )
    return success_response(
        data={
            "level": result["level"],
            "modePreference": result["mode_preference"],
            "educationContentLevel": result["education_content_level"],
            "requiresAssessment": result["requires_assessment"],
        },
        request_id=request_id,
    )


@router.get("/auth/privacy/status")
def privacy_status(
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = get_privacy_status(session, refresh_token=refresh_token, request_id=request_id)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )

    return success_response(
        data={"requests": result["requests"]},
        request_id=request_id,
    )


@router.post("/auth/privacy/export")
def privacy_export(
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    validate_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = request_data_export(session, refresh_token=refresh_token, request_id=request_id)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )

    return success_response(
        data={
            "status": result["status"],
            "request": result["request"],
        },
        request_id=request_id,
    )


@router.post("/auth/privacy/delete")
def privacy_delete(
    request: Request,
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    validate_csrf(request)
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = request_account_deletion(session, refresh_token=refresh_token, request_id=request_id)
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )

    return success_response(
        data={
            "status": result["status"],
            "processingDeadline": result["processing_deadline"],
            "request": result["request"],
        },
        request_id=request_id,
    )


@router.get("/auth/privacy/export/{request_id}/download")
def privacy_export_download(
    request: Request,
    request_id: int = Path(..., ge=1),
    req_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise UnauthorizedException("Refresh token required")

    result = get_privacy_export_download(
        session,
        refresh_token=refresh_token,
        lgpd_request_id=request_id,
        request_id=req_id,
    )
    if result.get("error_code") == "UNAUTHORIZED":
        raise UnauthorizedException("Invalid refresh token")
    if result.get("error_code") == "ACCESS_REVOKED":
        raise AppException(
            code="ACCESS_REVOKED",
            detail="Access revoked due to inactive subscription",
            status_code=403,
        )
    if result.get("error_code") == "FORBIDDEN":
        raise AppException(
            code="FORBIDDEN",
            detail="You are not allowed to access this export",
            status_code=403,
        )
    if result.get("error_code") == "EXPORT_NOT_READY":
        raise AppException(
            code="EXPORT_NOT_READY",
            detail="Export is not ready yet",
            status_code=409,
        )
    if result.get("error_code") == "EXPORT_EXPIRED":
        raise AppException(
            code="EXPORT_EXPIRED",
            detail="Export download window has expired",
            status_code=410,
        )
    if result.get("error_code") == "NOT_FOUND":
        raise AppException(
            code="NOT_FOUND",
            detail="Export not found",
            status_code=404,
        )

    return success_response(
        data={
            "requestId": result["request_id"],
            "fileName": result["file_name"],
            "contentType": result["content_type"],
            "contentBase64": result["content_base64"],
        },
        request_id=req_id,
    )


@router.get("/admin/ping")
def admin_ping(
    _user: User = Depends(require_roles("admin")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
):
    return success_response(data={"status": "ok", "area": "admin"}, request_id=request_id)


@router.get("/operator/ping")
def operator_ping(
    _user: User = Depends(require_roles("operador")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
):
    return success_response(data={"status": "ok", "area": "operator"}, request_id=request_id)


@router.get("/support/ping")
def support_ping(
    _user: User = Depends(require_roles("suporte")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
):
    return success_response(data={"status": "ok", "area": "support"}, request_id=request_id)


@router.get("/agents")
def agents_registry(
    _user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    items = [AgentRegistryItemResponse(**item).model_dump(by_alias=True) for item in list_agents(session=session)]
    return success_response(data={"items": items}, request_id=request_id)


@router.post("/agents/invoke")
async def invoke_agent_endpoint(
    payload: AgentInvokeRequest,
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    local_session = None
    agent = get_agent_by_name(session=session, agent_name=payload.agent_name)
    if agent is None:
        raise AppException(
            code="AGENT_NOT_FOUND",
            detail="Agent not found",
            status_code=404,
        )
    if agent.status != "active":
        raise AppException(
            code="AGENT_INACTIVE",
            detail="Agent is not active",
            status_code=409,
        )
    if not agent.engine_query_url:
        return success_response(
            data={
                "agentName": payload.agent_name,
                "status": "degraded",
                "message": "Agente sem endpoint configurado.",
            },
            request_id=request_id,
        )

    try:
        user_state = build_user_investor_state(user=current_user)
        local_session = None
        if payload.session_id:
            local_session = get_local_agent_session(
                session=session,
                user_id=current_user.id,
                agent_id=agent.id,
                session_id=payload.session_id,
            )
            if local_session is None:
                raise AppException(
                    code="AGENT_SESSION_NOT_FOUND",
                    detail="Agent session not found",
                    status_code=404,
                )
        elif not _is_stream_query_endpoint(agent.engine_query_url):
            created = await create_agent_session(
                endpoint=agent.engine_query_url,
                user_id=str(current_user.id),
                state=user_state,
                auth_token=settings.agent_engine_auth_token or None,
            )
            local_session = create_local_agent_session(
                session=session,
                user_id=current_user.id,
                agent_id=agent.id,
                session_id=created["sessionId"],
                session_name=created["sessionName"],
                state=user_state,
            )

        result = await invoke_agent(
            agent_name=payload.agent_name,
            payload=payload.input_data,
            endpoint=agent.engine_query_url,
            auth_token=settings.agent_engine_auth_token or None,
            session_id=local_session.session_id if local_session else None,
            user_id=str(current_user.id),
            state=user_state,
        )
        if isinstance(result, dict):
            result_code = result.get("code")
            if isinstance(result_code, int) and result_code >= 400:
                return success_response(
                    data={
                        "agentName": payload.agent_name,
                        "sessionId": local_session.session_id if local_session else payload.session_id,
                        "status": "degraded",
                        "message": str(result.get("message") or "Erro retornado pelo agente."),
                        "result": result,
                    },
                    request_id=request_id,
                )
        if local_session is not None:
            touch_local_agent_session(session=session, row=local_session)
        return success_response(
            data={
                "agentName": payload.agent_name,
                "sessionId": local_session.session_id if local_session else payload.session_id,
                "status": "success",
                "result": result,
            },
            request_id=request_id,
        )
    except CircuitOpenError:
        return success_response(
            data={
                "agentName": payload.agent_name,
                "sessionId": local_session.session_id if local_session else payload.session_id,
                "status": "degraded",
                "message": "Agente temporariamente indisponivel. Tente novamente em instantes.",
            },
            request_id=request_id,
        )
    except AgentEngineUnavailableError:
        return success_response(
            data={
                "agentName": payload.agent_name,
                "sessionId": local_session.session_id if local_session else payload.session_id,
                "status": "degraded",
                "message": "Servico de agentes indisponivel no momento.",
            },
            request_id=request_id,
        )


@router.post("/agents/sessions")
async def start_agent_session_endpoint(
    payload: AgentStartSessionRequest,
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    agent = get_agent_by_name(session=session, agent_name=payload.agent_name)
    if agent is None:
        raise AppException(
            code="AGENT_NOT_FOUND",
            detail="Agent not found",
            status_code=404,
        )
    if agent.status != "active":
        raise AppException(
            code="AGENT_INACTIVE",
            detail="Agent is not active",
            status_code=409,
        )
    if not agent.engine_query_url:
        raise AppException(
            code="AGENT_ENDPOINT_NOT_CONFIGURED",
            detail="Agent endpoint not configured",
            status_code=409,
        )

    user_state = build_user_investor_state(user=current_user)
    try:
        remote_session = await create_agent_session(
            endpoint=agent.engine_query_url,
            user_id=str(current_user.id),
            state=user_state,
            auth_token=settings.agent_engine_auth_token or None,
        )
    except AgentEngineUnavailableError as exc:
        raise AppException(
            code="AGENT_ENGINE_UNAVAILABLE",
            detail="Agent Engine unavailable to create session",
            status_code=503,
        ) from exc
    local_session = create_local_agent_session(
        session=session,
        user_id=current_user.id,
        agent_id=agent.id,
        session_id=remote_session["sessionId"],
        session_name=remote_session["sessionName"],
        state=user_state,
    )
    logger.info(
        "agent_session_created",
        user_id=current_user.id,
        agent_name=payload.agent_name,
        session_id=local_session.session_id,
        session_name=local_session.session_name,
    )
    return success_response(
        data={
            "agentName": payload.agent_name,
            "sessionId": local_session.session_id,
            "status": "created",
            "state": user_state,
        },
        request_id=request_id,
    )


@router.get("/trader/portfolio")
def trader_portfolio(
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
):
    # Simulação de dados financeiros já filtrados por user_id (AC8).
    positions = [
        {"userId": current_user.id, "symbol": "PETR4", "qty": 10, "avgPrice": 32.1},
        {"userId": current_user.id, "symbol": "VALE3", "qty": 4, "avgPrice": 58.0},
    ]
    return success_response(data={"positions": positions}, request_id=request_id)


@router.get("/trader/dashboard/performance")
def trader_dashboard_performance(
    query: DashboardPerformanceQuery = Depends(),
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
):
    result = get_trader_dashboard_performance(user=current_user, period=query.period)
    if result.get("error_code") == "INVALID_PERIOD":
        raise AppException(
            code="INVALID_PERIOD",
            detail="Invalid period. Use one of: 7d, 30d, 90d, all",
            status_code=400,
        )
    return success_response(
        data={
            "userId": result["user_id"],
            "period": result["period"],
            "portfolioVsCdi": result["portfolio_vs_cdi"],
            "accuracyRate": result["accuracy_rate"],
            "pnlAbsolute": result["pnl_absolute"],
            "pnlPercent": result["pnl_percent"],
        },
        request_id=request_id,
    )


@router.get("/trader/operations")
def trader_operations(
    query: TraderOperationsQuery = Depends(),
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    data = list_operations(
        session=session,
        user_id=current_user.id,
        start_date=_parse_date_boundary(query.start_date),
        end_date=_parse_date_boundary(query.end_date, end_of_day=True),
        asset=query.asset,
        market=query.market,
        result=query.result,
        sort_by=query.sort_by,
        sort_order=query.sort_order,
        page=query.page,
        page_size=query.page_size,
    )
    return success_response(
        data={
            "items": data["items"],
            "page": data["page"],
            "pageSize": data["page_size"],
            "total": data["total"],
            "totalPages": data["total_pages"],
        },
        request_id=request_id,
    )


@router.get("/trader/operations/export")
def trader_operations_export(
    start_date: str | None = Query(default=None, alias="startDate"),
    end_date: str | None = Query(default=None, alias="endDate"),
    asset: str | None = Query(default=None),
    market: str | None = Query(default=None),
    result: str | None = Query(default=None),
    sort_by: str = Query(default="date", alias="sortBy"),
    sort_order: str = Query(default="desc", alias="sortOrder"),
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    csv_content = export_operations_csv(
        session=session,
        user_id=current_user.id,
        start_date=_parse_date_boundary(start_date),
        end_date=_parse_date_boundary(end_date, end_of_day=True),
        asset=asset,
        market=market,
        result=result,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    generated_at = datetime.now(timezone.utc).strftime("%Y%m%d")
    return success_response(
        data={
            "fileName": f"operations-{generated_at}.csv",
            "contentType": "text/csv; charset=utf-8",
            "content": csv_content,
        },
        request_id=request_id,
    )


@router.get("/trader/gamification/progress")
def trader_gamification_progress(
    current_user: User = Depends(require_roles("trader")),
    _terms_ok: None = Depends(require_terms_accepted),
    _assessment_ok: None = Depends(require_assessment_completed),
    request_id: str = Depends(get_request_id),
    session: Session = Depends(get_session),
):
    result = get_trader_progress(session=session, user=current_user)
    response = TraderProgressResponse(
        userId=result["user_id"],
        currentRank=result["current_rank"],
        xpTotal=result["xp_total"],
        nextRank=result["next_rank"],
        nextRankXp=result["next_rank_xp"],
        xpToNextRank=result["xp_to_next_rank"],
        progressPercent=result["progress_percent"],
    )
    return success_response(data=response.model_dump(by_alias=True), request_id=request_id)
