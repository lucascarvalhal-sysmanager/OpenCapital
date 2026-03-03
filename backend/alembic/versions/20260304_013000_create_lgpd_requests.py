"""create lgpd requests table

Revision ID: 20260304_013000
Revises: 20260304_011000
Create Date: 2026-03-04 01:30:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260304_013000"
down_revision: str | None = "20260304_011000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "lgpd_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("request_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("artifact_path", sa.String(length=1024), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "request_type in ('deletion','export')",
            name="ck_lgpd_requests_request_type",
        ),
        sa.CheckConstraint(
            "status in ('requested','processing','completed','failed')",
            name="ck_lgpd_requests_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_lgpd_requests_requested_at"), "lgpd_requests", ["requested_at"], unique=False)
    op.create_index(op.f("ix_lgpd_requests_user_id"), "lgpd_requests", ["user_id"], unique=False)
    op.create_index("ix_lgpd_requests_user_type_status", "lgpd_requests", ["user_id", "request_type", "status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_lgpd_requests_user_type_status", table_name="lgpd_requests")
    op.drop_index(op.f("ix_lgpd_requests_user_id"), table_name="lgpd_requests")
    op.drop_index(op.f("ix_lgpd_requests_requested_at"), table_name="lgpd_requests")
    op.drop_table("lgpd_requests")
