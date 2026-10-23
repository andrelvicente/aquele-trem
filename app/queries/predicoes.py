"""Prediction query helpers."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Predicao


def get_modelos_disponiveis(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    variavel: str,
) -> list[str]:
    """Return distinct model names available for a municipality and crop."""
    rows = session.execute(
        select(Predicao.modelo)
        .where(
            Predicao.municipio_id == municipio_id,
            Predicao.cultura_id == cultura_id,
            Predicao.variavel == variavel,
        )
        .distinct()
        .order_by(Predicao.modelo)
    ).all()
    return [str(row.modelo) for row in rows]


def get_predicoes(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    modelo: str,
    variavel: str,
) -> pd.DataFrame:
    """Return predicted and actual values for the latest run of a municipality and crop."""
    latest_run_id = session.scalar(
        select(Predicao.run_id)
        .where(
            Predicao.municipio_id == municipio_id,
            Predicao.cultura_id == cultura_id,
            Predicao.modelo == modelo,
            Predicao.variavel == variavel,
        )
        .order_by(Predicao.id.desc())
        .limit(1)
    )
    filters = [
        Predicao.municipio_id == municipio_id,
        Predicao.cultura_id == cultura_id,
        Predicao.modelo == modelo,
        Predicao.variavel == variavel,
    ]
    if latest_run_id is not None:
        filters.append(Predicao.run_id == latest_run_id)
    rows = session.execute(
        select(
            Predicao.ano,
            Predicao.valor_real,
            Predicao.valor_previsto,
        )
        .where(*filters)
        .order_by(Predicao.ano)
    ).all()
    frame = pd.DataFrame(rows, columns=["ano", "valor_real", "valor_previsto"])
    for column in ("valor_real", "valor_previsto"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame
