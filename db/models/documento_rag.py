"""DocumentoRag ORM model."""

from __future__ import annotations

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Index, SmallInteger, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.constants import EMBEDDING_DIM


class DocumentoRag(Base):
    """RAG document with optional vector embedding (populated in CP6).

    ``conteudo_tsv`` is a generated column maintained by PostgreSQL and is not
    mapped here, so inserts never try to write it.
    """

    __tablename__ = "documentos_rag"
    __table_args__ = (
        UniqueConstraint("doc_tipo", "chave", name="uq_documentos_rag_tipo_chave"),
        Index(
            "uq_documentos_rag_par",
            "municipio_id",
            "cultura_id",
            unique=True,
            postgresql_where=text("municipio_id IS NOT NULL AND cultura_id IS NOT NULL"),
        ),
        Index("ix_documentos_rag_doc_tipo", "doc_tipo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    municipio_id: Mapped[int | None] = mapped_column(ForeignKey("municipios.id"), nullable=True)
    cultura_id: Mapped[int | None] = mapped_column(
        SmallInteger,
        ForeignKey("culturas.id"),
        nullable=True,
    )
    doc_tipo: Mapped[str] = mapped_column(String(32), nullable=False)
    chave: Mapped[str] = mapped_column(Text, nullable=False)
    conteudo: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIM),
        nullable=True,
    )

    municipio = relationship("Municipio", back_populates="documentos")
    cultura = relationship("Cultura", back_populates="documentos")
