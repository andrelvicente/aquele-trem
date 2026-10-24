"""Log RAG questions without personal data.

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-23
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rag_query_log",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("pergunta", sa.Text(), nullable=False),
        sa.Column("intent", postgresql.JSONB(), nullable=True),
        sa.Column("ferramenta", sa.Text(), nullable=True),
        sa.Column("modo", sa.String(length=32), nullable=False),
        sa.Column("latencia_ms", sa.Integer(), nullable=True),
        sa.Column("verificado", sa.Boolean(), nullable=True),
        sa.Column("feedback", sa.SmallInteger(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("rag_query_log")
