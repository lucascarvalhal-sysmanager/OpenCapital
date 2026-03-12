from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from app.api.deps import get_current_user
from app.core.exceptions import AppException
from app.core.response import success_response
from app.core.security import UserContext
from app.services.news_service import NewsService

router = APIRouter(prefix="/api/v1/news", tags=["news"])
AUTH_DEP = Depends(get_current_user)


def get_news_service() -> NewsService:
    return NewsService()


@router.get("")
def list_news(
    request: Request,
    limit: int = Query(20, ge=1, le=50, description="Items per page"),
    cursor: str | None = Query(None, description="Pagination cursor (published_at ISO)"),
    macrotheme: str | None = Query(None, description="Filter by macrotheme"),
    day: int | None = Query(None, ge=1, le=31, description="Filter by day"),
    month: int | None = Query(None, ge=1, le=12, description="Filter by month"),
    year: int | None = Query(None, ge=2020, description="Filter by year"),
    user: UserContext = AUTH_DEP,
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
    user: UserContext = AUTH_DEP,
):
    request_id = getattr(request.state, "request_id", None)
    service = get_news_service()
    article = service.get_news_by_route(
        macrotheme=macrotheme, year=year, month=month, day=day, slug=slug
    )
    if article is None:
        raise AppException(code="NEWS_NOT_FOUND", detail="Noticia nao encontrada", status_code=404)
    return success_response(article, request_id=request_id)
