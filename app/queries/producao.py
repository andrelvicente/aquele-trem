"""Production time-series query helpers."""

from __future__ import annotations

from typing import Any, cast

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.constants import TARGET_ESTADO
from db.models.cultura import Cultura
from db.models.municipio import Municipio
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


def get_anos_disponiveis(session: Session, *, cultura_slug: str) -> list[int]:
    """Return years with rows for one crop in MG, newest first."""
    rows = session.execute(
        select(ProducaoAgricola.ano)
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == TARGET_ESTADO, Cultura.slug == cultura_slug)
        .distinct()
        .order_by(ProducaoAgricola.ano.desc())
    ).scalars()
    return [int(ano) for ano in rows]


def get_producao_mapa(
    session: Session,
    *,
    cultura_slug: str,
    variavel: str,
    ano: int | None,
) -> pd.DataFrame:
    """Return one value per MG municipality for a crop, measure and period.

    With ``ano`` omitted, additive measures are summed. Yield is recalculated
    as total production divided by total harvested area. Production is stored
    in tonnes and yield in kg/ha, so that ratio is multiplied by 1000.
    """
    column = PRODUCAO_COLUMNS.get(variavel)
    if column is None:
        msg = f"Unsupported production variable: {variavel}"
        raise ValueError(msg)

    value_expr: ColumnElement[Any]
    if ano is None and variavel == "rendimento_medio":
        value_expr = func.sum(ProducaoAgricola.quantidade_produzida) * 1000 / func.nullif(
            func.sum(ProducaoAgricola.area_colhida),
            0,
        )
    elif ano is None:
        value_expr = func.sum(column)
    else:
        value_expr = cast("ColumnElement[Any]", column)

    statement = (
        select(Municipio.nome.label("municipio"), value_expr.label("valor"))
        .join(ProducaoAgricola, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == TARGET_ESTADO, Cultura.slug == cultura_slug)
    )
    if ano is None:
        statement = statement.group_by(Municipio.nome)
    else:
        statement = statement.where(ProducaoAgricola.ano == ano)
    statement = statement.order_by(Municipio.nome)

    rows = session.execute(statement).all()
    frame = pd.DataFrame(rows, columns=["municipio", "valor"])
    if not frame.empty:
        frame["valor"] = pd.to_numeric(frame["valor"], errors="coerce")
    return frame
