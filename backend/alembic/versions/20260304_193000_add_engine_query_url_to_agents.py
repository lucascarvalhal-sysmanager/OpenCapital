"""add engine_query_url to agents

Revision ID: 20260304_193000
Revises: 20260304_180000
Create Date: 2026-03-04 19:30:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260304_193000"
down_revision: str | None = "20260304_180000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("agents", sa.Column("engine_query_url", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("agents", "engine_query_url")
