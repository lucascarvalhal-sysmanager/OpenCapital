"""create agents registry

Revision ID: 20260304_180000
Revises: 20260304_013000
Create Date: 2026-03-04 18:00:00
"""

from collections.abc import Sequence
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260304_180000"
down_revision: str | None = "20260304_013000"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    now = datetime.now(timezone.utc)
    op.create_table(
        "agents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("action_label", sa.String(length=120), nullable=False),
        sa.Column("markets", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status in ('active','inactive')", name="ck_agents_status_valid"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_agents_name"), "agents", ["name"], unique=True)
    op.create_index(op.f("ix_agents_status"), "agents", ["status"], unique=False)

    op.bulk_insert(
        sa.table(
            "agents",
            sa.column("name", sa.String),
            sa.column("description", sa.String),
            sa.column("status", sa.String),
            sa.column("action_label", sa.String),
            sa.column("markets", sa.String),
            sa.column("created_at", sa.DateTime(timezone=True)),
            sa.column("updated_at", sa.DateTime(timezone=True)),
        ),
        [
            {
                "name": "Agente de Analise Tecnica",
                "description": "Analisa tendencia, suportes e resistencias por ativo.",
                "status": "active",
                "action_label": "Analisar ativo",
                "markets": "b3,indice,cripto",
                "created_at": now,
                "updated_at": now,
            },
            {
                "name": "Agente de Fluxo e Volume",
                "description": "Leitura de pressao compradora e vendedora em tempo real.",
                "status": "active",
                "action_label": "Ler fluxo",
                "markets": "b3,indice",
                "created_at": now,
                "updated_at": now,
            },
            {
                "name": "Agente de Padroes Historicos",
                "description": "Calcula probabilidades com base em cenarios anteriores.",
                "status": "inactive",
                "action_label": "Em breve",
                "markets": "b3,indice,cripto",
                "created_at": now,
                "updated_at": now,
            },
        ],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_agents_status"), table_name="agents")
    op.drop_index(op.f("ix_agents_name"), table_name="agents")
    op.drop_table("agents")
