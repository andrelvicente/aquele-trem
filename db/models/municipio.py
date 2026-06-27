"""Municipio ORM model."""

from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class Municipio(Base):
    """Municipality reference for Sudeste states."""

    __tablename__ = "municipios"
    __table_args__ = (UniqueConstraint("nome", "estado", name="uq_municipios_nome_estado"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    estado: Mapped[str] = mapped_column(String(2), nullable=False)

    producoes = relationship("ProducaoAgricola", back_populates="municipio")
    features = relationship("FeaturesMl", back_populates="municipio")
    clusters = relationship("Cluster", back_populates="municipio")
    predicoes = relationship("Predicao", back_populates="municipio")
    documentos = relationship("DocumentoRag", back_populates="municipio")
