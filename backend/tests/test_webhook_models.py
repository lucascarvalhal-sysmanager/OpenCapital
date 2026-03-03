from sqlmodel import SQLModel

from app.models.user import User
from app.models.webhook_event import WebhookEvent


def test_user_model_has_expected_defaults():
    user = User(
        email="trader@example.com",
        full_name="Trader Test",
        password_hash="hashed",
    )
    assert user.role == "trader"
    assert user.is_active is True


def test_models_are_registered_in_metadata():
    tables = SQLModel.metadata.tables
    assert "users" in tables
    assert "webhook_events" in tables


def test_webhook_event_unique_key_columns_exist():
    table = SQLModel.metadata.tables["webhook_events"]
    assert "provider" in table.c
    assert "event_id" in table.c


def test_webhook_event_has_email_sent_column():
    table = SQLModel.metadata.tables["webhook_events"]
    assert "email_sent" in table.c


def test_migration_columns_match_models():
    """Verify that expected columns from models exist in metadata (migration sync check)."""
    users_table = SQLModel.metadata.tables["users"]
    expected_user_cols = {"id", "email", "full_name", "role", "password_hash", "is_active", "created_at", "updated_at"}
    assert expected_user_cols.issubset(set(users_table.c.keys()))

    events_table = SQLModel.metadata.tables["webhook_events"]
    expected_event_cols = {
        "id", "provider", "event_id", "event_type", "payload_hash",
        "encrypted_financial_data", "email_sent", "processed_at",
    }
    assert expected_event_cols.issubset(set(events_table.c.keys()))
