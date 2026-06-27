"""Cluster ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, SmallInteger, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class Cluster(Base):
    """Clustering assignment per municipality and crop (populated in CP4)."""

    __tablename__ = "clusters"
    __table_args__ = (
        UniqueConstraint(
            "municipio_id",
            "cultura_id",
            "algoritmo",
            "run_id",
            name="uq_clusters_municipio_cultura_algoritmo_run",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    municipio_id: Mapped[int] = mapped_column(ForeignKey("municipios.id"), nullable=False)
    cultura_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("culturas.id"),
        nullable=False,
    )
    algoritmo: Mapped[str] = mapped_column(String(32), nullable=False)
    cluster_id: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    cluster_nome: Mapped[str | None] = mapped_column(String(64), nullable=True)
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)

    municipio = relationship("Municipio", back_populates="clusters")
    cultura = relationship("Cultura", back_populates="clusters")
