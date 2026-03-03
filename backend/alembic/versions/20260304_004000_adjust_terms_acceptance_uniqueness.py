"""adjust terms_acceptances uniqueness

Revision ID: 20260304_004000
Revises: 20260304_001000
Create Date: 2026-03-04 00:40:00
"""

from collections.abc import Sequence

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "20260304_004000"
down_revision: str | None = "20260304_001000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("terms_acceptances") as batch_op:
        batch_op.drop_constraint("uq_terms_acceptances_user_id", type_="unique")
        batch_op.create_unique_constraint(
            "uq_terms_acceptances_user_terms_privacy_version",
            ["user_id", "terms_version", "privacy_version"],
        )


def downgrade() -> None:
    with op.batch_alter_table("terms_acceptances") as batch_op:
        batch_op.drop_constraint(
            "uq_terms_acceptances_user_terms_privacy_version",
            type_="unique",
        )
        batch_op.create_unique_constraint("uq_terms_acceptances_user_id", ["user_id"])
