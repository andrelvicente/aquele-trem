"""Add unique constraint on documentos_rag (municipio_id, cultura_id).

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-28
"""

from __future__ import annotations

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_documentos_rag_municipio_cultura",
        "documentos_rag",
        ["municipio_id", "cultura_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_documentos_rag_municipio_cultura",
        "documentos_rag",
        type_="unique",
    )
