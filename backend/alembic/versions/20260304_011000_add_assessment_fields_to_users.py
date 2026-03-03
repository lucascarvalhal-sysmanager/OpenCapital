"""add assessment fields to users

Revision ID: 20260304_011000
Revises: 20260304_004000
Create Date: 2026-03-04 01:10:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260304_011000"
down_revision: str | None = "20260304_004000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("assessment_level", sa.String(length=32), nullable=True))
    op.add_column(
        "users", sa.Column("assessment_mode_preference", sa.String(length=32), nullable=True)
    )
    op.add_column("users", sa.Column("assessment_answers_json", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("assessment_completed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "assessment_completed_at")
    op.drop_column("users", "assessment_answers_json")
    op.drop_column("users", "assessment_mode_preference")
    op.drop_column("users", "assessment_level")
