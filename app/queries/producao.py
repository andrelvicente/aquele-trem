"""Production time-series query helpers."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models.producao_agricola import PRODUCAO_COLUMNS, ProducaoAgricola


def get_serie_historica(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    variavel: str,
) -> pd.DataFrame:
    """Return historical production values for a municipality and crop."""
    column = PRODUCAO_COLUMNS.get(variavel)
    if column is None:
        msg = f"Unsupported production variable: {variavel}"
        raise ValueError(msg)

    rows = session.execute(
        select(ProducaoAgricola.ano, column.label("valor"))
        .where(
            ProducaoAgricola.municipio_id == municipio_id,
            ProducaoAgricola.cultura_id == cultura_id,
        )
        .order_by(ProducaoAgricola.ano)
    ).all()
    frame = pd.DataFrame(rows, columns=["ano", "valor"])
    if not frame.empty:
        frame["valor"] = pd.to_numeric(frame["valor"], errors="coerce")
    return frame
