from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class TermsAcceptance(SQLModel, table=True):
    __tablename__ = "terms_acceptances"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "terms_version",
            "privacy_version",
            name="uq_terms_acceptances_user_terms_privacy_version",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, foreign_key="users.id")
    terms_version: str = Field(max_length=64)
    privacy_version: str = Field(max_length=64)
    accepted_terms: bool = Field(default=False)
    accepted_privacy: bool = Field(default=False)
    accepted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
