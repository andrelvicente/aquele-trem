"""Backtest tools. 2025 is an observed one-step forecast, not a future projection."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cultura, Municipio, Predicao
from rag.constants import FORECAST_VARIABLE, FORECAST_YEAR
from rag.tools.result import ToolResult

_NOTA = "backtest one-step com lags observados; modelo treinado até 2019 (ADR 006)"


def forecast_vs_actual(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    ano: int = FORECAST_YEAR,
    modelos: list[str] | None = None,
) -> ToolResult:
    """Predicted versus observed production for each model in the latest run."""
    latest_id = session.scalar(
        select(Predicao.id)
        .where(
            Predicao.municipio_id == municipio_id,
            Predicao.cultura_id == cultura_id,
            Predicao.ano == ano,
            Predicao.variavel == FORECAST_VARIABLE,
        )
        .order_by(Predicao.id.desc())
        .limit(1)
    )
    municipio = session.scalar(select(Municipio.nome).where(Municipio.id == municipio_id))
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    if latest_id is None:
        return ToolResult(
            ferramenta="forecast_vs_actual",
            colunas=("modelo", "valor_previsto", "valor_real", "erro_percentual"),
            linhas=(),
            unidade="t",
            proveniencia={"tabela": "predicoes", "ano": ano, "n_linhas": 0},
            vazio=True,
            nota=_NOTA,
        )
    run_id = session.scalar(select(Predicao.run_id).where(Predicao.id == latest_id))
    filters = [
        Predicao.municipio_id == municipio_id,
        Predicao.cultura_id == cultura_id,
        Predicao.ano == ano,
        Predicao.variavel == FORECAST_VARIABLE,
        Predicao.run_id == run_id,
    ]
    if modelos:
        filters.append(Predicao.modelo.in_(modelos))
    rows = session.execute(
        select(Predicao.modelo, Predicao.valor_previsto, Predicao.valor_real)
        .where(*filters)
        .order_by(Predicao.modelo)
    ).all()
    linhas = []
    for row in rows:
        previsto = None if row.valor_previsto is None else float(row.valor_previsto)
        real = None if row.valor_real is None else float(row.valor_real)
        erro_abs = None if previsto is None or real is None else previsto - real
        erro_pct = None
        if erro_abs is not None and real not in (None, 0):
            erro_pct = 100.0 * erro_abs / real
        linhas.append(
            {
                "municipio": municipio,
                "cultura": cultura,
                "ano": ano,
                "modelo": str(row.modelo),
                "valor_previsto": previsto,
                "valor_real": real,
                "erro_absoluto": erro_abs,
                "erro_percentual": erro_pct,
            }
        )
    return ToolResult(
        ferramenta="forecast_vs_actual",
        colunas=(
            "modelo",
            "valor_previsto",
            "valor_real",
            "erro_absoluto",
            "erro_percentual",
        ),
        linhas=tuple(linhas),
        unidade="t",
        proveniencia={
            "tabela": "predicoes",
            "variavel": FORECAST_VARIABLE,
            "ano": ano,
            "run_id": None if run_id is None else str(run_id),
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
        nota=_NOTA,
    )
