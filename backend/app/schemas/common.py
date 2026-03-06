from datetime import datetime

from pydantic import BaseModel


class MetaSchema(BaseModel):
    timestamp: datetime
    request_id: str


class HealthPayload(BaseModel):
    status: str


class HealthResponse(BaseModel):
    data: HealthPayload
    meta: MetaSchema


class ErrorContent(BaseModel):
    code: str
    detail: str
    field: str | None = None


class ErrorResponse(BaseModel):
    error: ErrorContent
    meta: MetaSchema
