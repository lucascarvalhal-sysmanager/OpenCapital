from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class WebhookEvent(SQLModel, table=True):
    __tablename__ = "webhook_events"
    __table_args__ = (
        UniqueConstraint("provider", "event_id", name="uq_webhook_events_provider_event_id"),
    )

    id: int | None = Field(default=None, primary_key=True)
    provider: str = Field(max_length=50)
    event_id: str = Field(max_length=255)
    event_type: str = Field(max_length=100)
    payload_hash: str = Field(max_length=64, index=True)
    encrypted_financial_data: str | None = Field(default=None)
    email_sent: bool = Field(default=False)
    processed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
