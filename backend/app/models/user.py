from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import CheckConstraint, UniqueConstraint
from pydantic import field_validator
from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint(
            "role in ('trader','operador','admin','suporte')",
            name="ck_users_role_valid",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=255)
    full_name: str = Field(max_length=255)
    role: str = Field(default="trader", max_length=50)
    password_hash: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    auth_version: int = Field(default=0, ge=0)
    assessment_level: str | None = Field(default=None, max_length=32)
    assessment_mode_preference: str | None = Field(default=None, max_length=32)
    assessment_answers_json: str | None = Field(default=None)
    assessment_completed_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": sa.func.now()},
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        allowed_roles = {"trader", "operador", "admin", "suporte"}
        if value not in allowed_roles:
            raise ValueError(f"Invalid role: {value}")
        return value
