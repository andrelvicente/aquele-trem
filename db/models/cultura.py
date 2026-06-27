"""Cultura ORM model."""

from __future__ import annotations

from sqlalchemy import SmallInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class Cultura(Base):
    """Crop reference table."""

    __tablename__ = "culturas"
    __table_args__ = (UniqueConstraint("slug", name="uq_culturas_slug"),)

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(32), nullable=False)
    nome_display: Mapped[str] = mapped_column(String(80), nullable=False)

    producoes = relationship("ProducaoAgricola", back_populates="cultura")
    features = relationship("FeaturesMl", back_populates="cultura")
    clusters = relationship("Cluster", back_populates="cultura")
    predicoes = relationship("Predicao", back_populates="cultura")
    documentos = relationship("DocumentoRag", back_populates="cultura")
