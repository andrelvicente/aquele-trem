"""FeaturesMl ORM model."""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, SmallInteger, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class FeaturesMl(Base):
    """Engineered ML features per municipality and crop (populated in CP3)."""

    __tablename__ = "features_ml"
    __table_args__ = (
        UniqueConstraint("municipio_id", "cultura_id", name="uq_features_municipio_cultura"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    municipio_id: Mapped[int] = mapped_column(ForeignKey("municipios.id"), nullable=False)
    cultura_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("culturas.id"),
        nullable=False,
    )
    produtividade_media: Mapped[float | None] = mapped_column(Float, nullable=True)
    cagr: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatilidade: Mapped[float | None] = mapped_column(Float, nullable=True)
    cv: Mapped[float | None] = mapped_column(Float, nullable=True)
    area_media: Mapped[float | None] = mapped_column(Float, nullable=True)
    valor_medio: Mapped[float | None] = mapped_column(Float, nullable=True)

    municipio = relationship("Municipio", back_populates="features")
    cultura = relationship("Cultura", back_populates="features")
