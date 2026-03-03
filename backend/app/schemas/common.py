from pydantic import BaseModel
from typing import Any, Optional, List
from datetime import datetime


class Meta(BaseModel):
    timestamp: datetime
    request_id: str


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class ErrorDetail(BaseModel):
    code: str
    detail: str
    field: Optional[str] = None
    fields: Optional[List[dict]] = None


class ApiResponse(BaseModel):
    data: Optional[Any] = None
    error: Optional[ErrorDetail] = None
    meta: Meta


class PaginatedMeta(Meta):
    page: int
    page_size: int
    total: int
    total_pages: int


class PaginatedResponse(BaseModel):
    data: Optional[list] = None
    error: Optional[ErrorDetail] = None
    meta: PaginatedMeta
