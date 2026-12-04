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


_CAFE_TOTAL_SLUG = "cafe"
_PREDOMINANTE_COLUMNS = ["municipio", "cultura_slug", "cultura", "valor"]


def _mapa_valor_expr(variavel: str, *, ano: int | None) -> ColumnElement[Any]:
    """Return the SQL expression for one measure over a map period."""
    column = PRODUCAO_COLUMNS.get(variavel)
    if column is None:
        msg = f"Unsupported production variable: {variavel}"
        raise ValueError(msg)
    if ano is None and variavel == "rendimento_medio":
        return (
            func.sum(ProducaoAgricola.quantidade_produzida)
            * 1000
            / func.nullif(
                func.sum(ProducaoAgricola.area_colhida),
                0,
            )
        )
    if ano is None:
        return func.sum(column)
    return cast("ColumnElement[Any]", column)


def _vencedor_por_municipio(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep the highest value per municipality. Ties follow the display name."""
    if frame.empty:
        return pd.DataFrame(columns=_PREDOMINANTE_COLUMNS)
    valid = frame.dropna(subset=["valor"])
    if valid.empty:
        return pd.DataFrame(columns=_PREDOMINANTE_COLUMNS)
    ordered = valid.sort_values(
        ["municipio", "valor", "cultura"],
        ascending=[True, False, True],
    )
    return (
        ordered.drop_duplicates(subset=["municipio"], keep="first")
        .loc[:, _PREDOMINANTE_COLUMNS]
        .reset_index(drop=True)
    )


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
    value_expr = _mapa_valor_expr(variavel, ano=ano)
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


def get_anos_predominante(session: Session) -> list[int]:
    """Return years with rows for the crops that compete on the predominant map."""
    rows = session.execute(
        select(ProducaoAgricola.ano)
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == TARGET_ESTADO, Cultura.slug != _CAFE_TOTAL_SLUG)
        .distinct()
        .order_by(ProducaoAgricola.ano.desc())
    ).scalars()
    return [int(ano) for ano in rows]


def get_cultura_predominante(
    session: Session,
    *,
    variavel: str,
    ano: int | None,
) -> pd.DataFrame:
    """Return the leading crop of each MG municipality for a measure and period.

    Café total is excluded because it is the sum of arábica and canephora.
    A missing measure does not compete. Equal values keep the first display name.
    """
    value_expr = _mapa_valor_expr(variavel, ano=ano)
    statement = (
        select(
            Municipio.nome.label("municipio"),
            Cultura.slug.label("cultura_slug"),
            Cultura.nome_display.label("cultura"),
            value_expr.label("valor"),
        )
        .join(ProducaoAgricola, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == TARGET_ESTADO, Cultura.slug != _CAFE_TOTAL_SLUG)
    )
    if ano is None:
        statement = statement.group_by(Municipio.nome, Cultura.slug, Cultura.nome_display)
    else:
        statement = statement.where(ProducaoAgricola.ano == ano)

    rows = session.execute(statement).all()
    frame = pd.DataFrame(rows, columns=_PREDOMINANTE_COLUMNS)
    if not frame.empty:
        frame["valor"] = pd.to_numeric(frame["valor"], errors="coerce")
    return _vencedor_por_municipio(frame)
