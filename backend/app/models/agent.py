from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel


class Agent(SQLModel, table=True):
    __tablename__ = "agents"
    __table_args__ = (
        CheckConstraint("status in ('active','inactive')", name="ck_agents_status_valid"),
    )

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=120, unique=True, index=True)
    description: str = Field(max_length=500)
    status: str = Field(default="active", max_length=16, index=True)
    action_label: str = Field(default="Abrir agente", max_length=120)
    markets: str = Field(default="b3,indice,cripto", max_length=120)
    engine_query_url: str | None = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column_kwargs={"onupdate": sa.func.now()},
    )
