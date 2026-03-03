from datetime import datetime, timezone

from sqlmodel import SQLModel

from app.models.refresh_token import RefreshToken
from app.models.terms_acceptance import TermsAcceptance
from app.models.user import User


def test_user_has_role_check_constraint():
    table = SQLModel.metadata.tables["users"]
    constraints = {constraint.name for constraint in table.constraints}
    assert "ck_users_role_valid" in constraints


def test_user_accepts_valid_roles():
    for role in ("trader", "operador", "admin", "suporte"):
        user = User(
            email=f"{role}@example.com",
            full_name=role,
            role=role,
            password_hash="hash",
        )
        assert user.role == role


def test_refresh_token_model_defaults():
    token = RefreshToken(
        user_id=1,
        token_id_hash="abc123",
        expires_at=datetime.now(timezone.utc),
    )
    assert token.revoked_at is None
    assert token.created_at is not None


def test_refresh_token_is_registered_in_metadata():
    assert "refresh_tokens" in SQLModel.metadata.tables


def test_terms_acceptance_model_defaults():
    acceptance = TermsAcceptance(
        user_id=1,
        terms_version="v1",
        privacy_version="v1",
        accepted_terms=True,
        accepted_privacy=True,
    )
    assert acceptance.accepted_at is not None
    assert acceptance.created_at is not None
    assert acceptance.updated_at is not None


def test_terms_acceptance_is_registered_in_metadata():
    assert "terms_acceptances" in SQLModel.metadata.tables
