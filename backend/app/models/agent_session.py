from datetime import datetime, timezone

import sqlalchemy as sa
from sqlmodel import Field, SQLModel


class AgentSession(SQLModel, table=True):
    __tablename__ = "agent_sessions"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, nullable=False)
    agent_id: int = Field(index=True, nullable=False)
    session_id: str = Field(index=True, nullable=False, max_length=128)
    session_name: str = Field(nullable=False, max_length=255)
    state_json: str = Field(nullable=False)
    is_active: bool = Field(default=True, nullable=False)
    last_used_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": sa.func.now()},
    )
