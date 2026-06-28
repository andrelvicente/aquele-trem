"""DocumentoRag ORM model."""

from __future__ import annotations

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, SmallInteger, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from db.constants import EMBEDDING_DIM


class DocumentoRag(Base):
    """RAG document with optional vector embedding (populated in CP6)."""

    __tablename__ = "documentos_rag"
    __table_args__ = (
        UniqueConstraint(
            "municipio_id",
            "cultura_id",
            name="uq_documentos_rag_municipio_cultura",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    municipio_id: Mapped[int] = mapped_column(ForeignKey("municipios.id"), nullable=False)
    cultura_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("culturas.id"),
        nullable=False,
    )
    conteudo: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIM),
        nullable=True,
    )

    municipio = relationship("Municipio", back_populates="documentos")
    cultura = relationship("Cultura", back_populates="documentos")
