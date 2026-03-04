from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import CheckConstraint, ForeignKey
from sqlmodel import Field, SQLModel


class Operation(SQLModel, table=True):
    __tablename__ = "operations"
    __table_args__ = (
        CheckConstraint("market in ('b3','indice','cripto')", name="ck_operations_market_valid"),
        CheckConstraint("operation_type in ('compra','venda')", name="ck_operations_type_valid"),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(sa_column=sa.Column(sa.Integer, ForeignKey("users.id"), nullable=False, index=True))
    occurred_at: datetime = Field(index=True)
    asset: str = Field(max_length=32, index=True)
    market: str = Field(max_length=16, index=True)
    operation_type: str = Field(max_length=16)
    entry_price: float
    exit_price: float
    result_amount: float = Field(index=True)
    agent_responsible: str | None = Field(default=None, max_length=255)
    agent_recommendation: str | None = Field(default=None, max_length=1000)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

