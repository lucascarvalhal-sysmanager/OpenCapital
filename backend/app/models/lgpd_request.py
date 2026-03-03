from datetime import datetime, timezone

from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel


class LgpdRequest(SQLModel, table=True):
    __tablename__ = "lgpd_requests"
    __table_args__ = (
        CheckConstraint("request_type in ('deletion','export')", name="ck_lgpd_requests_request_type"),
        CheckConstraint(
            "status in ('requested','processing','completed','failed')",
            name="ck_lgpd_requests_status",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    request_type: str = Field(max_length=32)
    status: str = Field(default="requested", max_length=32)
    requested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
    processed_at: datetime | None = Field(default=None)
    expires_at: datetime | None = Field(default=None)
    artifact_path: str | None = Field(default=None, max_length=1024)
    metadata_json: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
