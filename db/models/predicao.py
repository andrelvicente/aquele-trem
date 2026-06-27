"""Predicao ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import BigInteger, Float, ForeignKey, SmallInteger, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class Predicao(Base):
    """Prediction outputs per municipality, crop, and year (populated in CP5)."""

    __tablename__ = "predicoes"
    __table_args__ = (
        UniqueConstraint(
            "municipio_id",
            "cultura_id",
            "ano",
            "modelo",
            "variavel",
            "run_id",
            name="uq_predicoes_natural_key",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    municipio_id: Mapped[int] = mapped_column(ForeignKey("municipios.id"), nullable=False)
    cultura_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("culturas.id"),
        nullable=False,
    )
    ano: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    modelo: Mapped[str] = mapped_column(String(32), nullable=False)
    variavel: Mapped[str] = mapped_column(String(32), nullable=False)
    valor_real: Mapped[float | None] = mapped_column(Float, nullable=True)
    valor_previsto: Mapped[float | None] = mapped_column(Float, nullable=True)
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)

    municipio = relationship("Municipio", back_populates="predicoes")
    cultura = relationship("Cultura", back_populates="predicoes")
