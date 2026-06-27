"""Initial database schema for CP2."""

from __future__ import annotations

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

EMBEDDING_DIM = 1536


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "municipios",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("estado", sa.String(length=2), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nome", "estado", name="uq_municipios_nome_estado"),
    )

    op.create_table(
        "culturas",
        sa.Column("id", sa.SmallInteger(), autoincrement=True, nullable=False),
        sa.Column("slug", sa.String(length=32), nullable=False),
        sa.Column("nome_display", sa.String(length=80), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_culturas_slug"),
    )

    op.create_table(
        "producao_agricola",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("municipio_id", sa.Integer(), nullable=False),
        sa.Column("cultura_id", sa.SmallInteger(), nullable=False),
        sa.Column("ano", sa.SmallInteger(), nullable=False),
        sa.Column("area_plantada", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("area_colhida", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("quantidade_produzida", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("rendimento_medio", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.Column("valor_producao", sa.Numeric(precision=18, scale=4), nullable=True),
        sa.ForeignKeyConstraint(["cultura_id"], ["culturas.id"]),
        sa.ForeignKeyConstraint(["municipio_id"], ["municipios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "municipio_id",
            "cultura_id",
            "ano",
            name="uq_producao_municipio_cultura_ano",
        ),
    )
    op.create_index(
        "ix_producao_municipio_cultura",
        "producao_agricola",
        ["municipio_id", "cultura_id"],
    )

    op.create_table(
        "features_ml",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("municipio_id", sa.Integer(), nullable=False),
        sa.Column("cultura_id", sa.SmallInteger(), nullable=False),
        sa.Column("produtividade_media", sa.Float(), nullable=True),
        sa.Column("cagr", sa.Float(), nullable=True),
        sa.Column("volatilidade", sa.Float(), nullable=True),
        sa.Column("cv", sa.Float(), nullable=True),
        sa.Column("area_media", sa.Float(), nullable=True),
        sa.Column("valor_medio", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["cultura_id"], ["culturas.id"]),
        sa.ForeignKeyConstraint(["municipio_id"], ["municipios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "municipio_id",
            "cultura_id",
            name="uq_features_municipio_cultura",
        ),
    )

    op.create_table(
        "clusters",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("municipio_id", sa.Integer(), nullable=False),
        sa.Column("cultura_id", sa.SmallInteger(), nullable=False),
        sa.Column("algoritmo", sa.String(length=32), nullable=False),
        sa.Column("cluster_id", sa.SmallInteger(), nullable=False),
        sa.Column("cluster_nome", sa.String(length=64), nullable=True),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["cultura_id"], ["culturas.id"]),
        sa.ForeignKeyConstraint(["municipio_id"], ["municipios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "municipio_id",
            "cultura_id",
            "algoritmo",
            "run_id",
            name="uq_clusters_municipio_cultura_algoritmo_run",
        ),
    )

    op.create_table(
        "predicoes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("municipio_id", sa.Integer(), nullable=False),
        sa.Column("cultura_id", sa.SmallInteger(), nullable=False),
        sa.Column("ano", sa.SmallInteger(), nullable=False),
        sa.Column("modelo", sa.String(length=32), nullable=False),
        sa.Column("variavel", sa.String(length=32), nullable=False),
        sa.Column("valor_real", sa.Float(), nullable=True),
        sa.Column("valor_previsto", sa.Float(), nullable=True),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["cultura_id"], ["culturas.id"]),
        sa.ForeignKeyConstraint(["municipio_id"], ["municipios.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "municipio_id",
            "cultura_id",
            "ano",
            "modelo",
            "variavel",
            "run_id",
            name="uq_predicoes_natural_key",
        ),
    )

    op.create_table(
        "documentos_rag",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("municipio_id", sa.Integer(), nullable=False),
        sa.Column("cultura_id", sa.SmallInteger(), nullable=False),
        sa.Column("conteudo", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("embedding", Vector(EMBEDDING_DIM), nullable=True),
        sa.ForeignKeyConstraint(["cultura_id"], ["culturas.id"]),
        sa.ForeignKeyConstraint(["municipio_id"], ["municipios.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        """
        CREATE INDEX ix_documentos_rag_embedding_hnsw
        ON documentos_rag
        USING hnsw (embedding vector_cosine_ops)
        """
    )


def downgrade() -> None:
    op.drop_index("ix_documentos_rag_embedding_hnsw", table_name="documentos_rag")
    op.drop_table("documentos_rag")
    op.drop_table("predicoes")
    op.drop_table("clusters")
    op.drop_table("features_ml")
    op.drop_index("ix_producao_municipio_cultura", table_name="producao_agricola")
    op.drop_table("producao_agricola")
    op.drop_table("culturas")
    op.drop_table("municipios")
    op.execute("DROP EXTENSION IF EXISTS vector")
