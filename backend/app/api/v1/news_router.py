from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from starlette.responses import JSONResponse

from app.api.deps import get_current_user, get_optional_user

OPTIONAL_USER_DEP = Depends(get_optional_user)
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.services.news_service import NewsService
from app.services.pluggy_service import PluggyService

router = APIRouter(prefix="/api/v1/news", tags=["news"])
AUTH_DEP = Depends(get_current_user)


def get_news_service() -> NewsService:
    return NewsService()


def _get_pluggy_service() -> PluggyService:
    return PluggyService()


@router.get("")
def list_news(
    request: Request,
    limit: int = Query(20, ge=1, le=50, description="Items per page"),
    cursor: str | None = Query(None, description="Pagination cursor (published_at ISO)"),
    macrotheme: str | None = Query(None, description="Filter by macrotheme"),
    day: int | None = Query(None, ge=1, le=31, description="Filter by day"),
    month: int | None = Query(None, ge=1, le=12, description="Filter by month"),
    year: int | None = Query(None, ge=2020, description="Filter by year"),
    user: UserContext | None = OPTIONAL_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_news_service()
    data = service.list_news(
        limit=limit,
        cursor=cursor,
        macrotheme=macrotheme,
        day=day,
        month=month,
        year=year,
        user_id=user.uid if user else None,
    )
    return success_response(data, request_id=request_id)


@router.get("/recommended")
def get_recommended_news(
    request: Request,
    user: UserContext = AUTH_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    pluggy_svc = _get_pluggy_service()
    news_svc = get_news_service()
    macrothemes = pluggy_svc.get_portfolio_macrothemes(user.uid)
    data = news_svc.get_recommended_news(
        user_id=user.uid,
        macrothemes=macrothemes or None,
        limit=4,
    )
    return success_response(data, request_id=request_id)


@router.get("/{macrotheme}/{year}/{month}/{day}/{slug}")
def get_news_detail(
    macrotheme: str,
    year: int,
    month: int,
    day: int,
    slug: str,
    request: Request,
    user: UserContext | None = OPTIONAL_USER_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_news_service()
    article = service.get_news_by_route(
        macrotheme=macrotheme, year=year, month=month, day=day, slug=slug,
        user_id=user.uid if user else None,
    )
    if article is None:
        raise AppException(code="NEWS_NOT_FOUND", detail="Noticia nao encontrada", status_code=404)
    return success_response(article, request_id=request_id)


@router.post("/{news_id}/like")
def toggle_like(
    news_id: str,
    request: Request,
    user: UserContext = AUTH_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_news_service()
    result = service.toggle_like(news_id=news_id, user_id=user.uid)
    if result is None:
        raise AppException(code="NEWS_NOT_FOUND", detail="Noticia nao encontrada", status_code=404)
    status_code = 201 if result["liked"] else 200
    body = success_response(result, request_id=request_id)
    return JSONResponse(content=body, status_code=status_code)
