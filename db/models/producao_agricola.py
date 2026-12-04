"""ProducaoAgricola ORM model."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import BigInteger, ForeignKey, Numeric, SmallInteger, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class ProducaoAgricola(Base):
    """Normalized agricultural production time series."""

    __tablename__ = "producao_agricola"
    __table_args__ = (
        UniqueConstraint(
            "municipio_id",
            "cultura_id",
            "ano",
            name="uq_producao_municipio_cultura_ano",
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
    area_plantada: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    area_colhida: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    quantidade_produzida: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    rendimento_medio: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    valor_producao: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)

    municipio = relationship("Municipio", back_populates="producoes")
    cultura = relationship("Cultura", back_populates="producoes")


PRODUCAO_COLUMNS = {
    "quantidade_produzida": ProducaoAgricola.quantidade_produzida,
    "area_plantada": ProducaoAgricola.area_plantada,
    "area_colhida": ProducaoAgricola.area_colhida,
    "rendimento_medio": ProducaoAgricola.rendimento_medio,
    "valor_producao": ProducaoAgricola.valor_producao,
}
