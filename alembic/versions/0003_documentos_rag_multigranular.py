"""Multigranular RAG documents: natural key, nullable FKs and Portuguese tsvector.

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-23
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "documentos_rag",
        sa.Column("doc_tipo", sa.String(length=32), nullable=False, server_default="par"),
    )
    op.add_column("documentos_rag", sa.Column("chave", sa.Text(), nullable=True))
    op.execute(
        "UPDATE documentos_rag SET chave = 'par:' || municipio_id || ':' || cultura_id "
        "WHERE chave IS NULL"
    )
    op.alter_column("documentos_rag", "chave", nullable=False)
    op.alter_column("documentos_rag", "doc_tipo", server_default=None)
    op.alter_column("documentos_rag", "municipio_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column(
        "documentos_rag",
        "cultura_id",
        existing_type=sa.SmallInteger(),
        nullable=True,
    )
    op.drop_constraint(
        "uq_documentos_rag_municipio_cultura",
        "documentos_rag",
        type_="unique",
    )
    op.create_unique_constraint(
        "uq_documentos_rag_tipo_chave",
        "documentos_rag",
        ["doc_tipo", "chave"],
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_documentos_rag_par ON documentos_rag "
        "(municipio_id, cultura_id) "
        "WHERE municipio_id IS NOT NULL AND cultura_id IS NOT NULL"
    )
    op.create_index("ix_documentos_rag_doc_tipo", "documentos_rag", ["doc_tipo"])
    op.execute(
        "ALTER TABLE documentos_rag ADD COLUMN conteudo_tsv tsvector "
        "GENERATED ALWAYS AS (to_tsvector('portuguese', conteudo)) STORED"
    )
    op.execute("CREATE INDEX ix_documentos_rag_tsv ON documentos_rag USING GIN (conteudo_tsv)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_documentos_rag_tsv")
    op.execute("ALTER TABLE documentos_rag DROP COLUMN IF EXISTS conteudo_tsv")
    op.drop_index("ix_documentos_rag_doc_tipo", table_name="documentos_rag")
    op.execute("DROP INDEX IF EXISTS uq_documentos_rag_par")
    op.drop_constraint("uq_documentos_rag_tipo_chave", "documentos_rag", type_="unique")
    op.execute("DELETE FROM documentos_rag WHERE municipio_id IS NULL OR cultura_id IS NULL")
    op.create_unique_constraint(
        "uq_documentos_rag_municipio_cultura",
        "documentos_rag",
        ["municipio_id", "cultura_id"],
    )
    op.alter_column("documentos_rag", "municipio_id", existing_type=sa.Integer(), nullable=False)
    op.alter_column(
        "documentos_rag",
        "cultura_id",
        existing_type=sa.SmallInteger(),
        nullable=False,
    )
    op.drop_column("documentos_rag", "chave")
    op.drop_column("documentos_rag", "doc_tipo")
