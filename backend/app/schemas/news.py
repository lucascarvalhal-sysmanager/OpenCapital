from __future__ import annotations

from pydantic import BaseModel


class NewsReference(BaseModel):
    source_name: str
    source_logo: str | None = None
    link: str
    title: str


class NewsParagraph(BaseModel):
    text: str
    references: list[NewsReference] = []


class NewsListItem(BaseModel):
    id: str
    title: str
    slug: str
    macrotheme: str
    theme: str
    thumbnail: str | None = None
    published_at: str
    year: int
    month: int
    day: int
    liked: bool = False
    like_count: int = 0


class NewsDetail(NewsListItem):
    paragraphs: list[NewsParagraph] = []
    title_references: list[NewsReference] = []
    type: str | None = None
    created_at: str | None = None


class NewsListResponse(BaseModel):
    items: list[NewsListItem]
    cursor_next: str | None = None


class LikeResponse(BaseModel):
    liked: bool
    like_count: int
