"""Statewide crop documents for Minas Gerais."""

from __future__ import annotations

from typing import cast

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cultura, Municipio, ProducaoAgricola
from ml.prediction.constants import TARGET_ESTADO
from rag.answer.format import format_number, format_pct
from rag.documents.generator import GeneratedDocument


def _frame(session: Session, estado: str) -> pd.DataFrame:
    rows = session.execute(
        select(
            ProducaoAgricola.municipio_id,
            ProducaoAgricola.ano,
            ProducaoAgricola.quantidade_produzida,
            ProducaoAgricola.area_colhida,
            ProducaoAgricola.valor_producao,
            ProducaoAgricola.rendimento_medio,
            Municipio.nome.label("municipio"),
            Cultura.id.label("cultura_id"),
            Cultura.slug.label("cultura_slug"),
            Cultura.nome_display.label("cultura_nome"),
        )
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == estado)
    ).all()
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    for column in ("quantidade_produzida", "area_colhida", "valor_producao", "rendimento_medio"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def cultura_text(slug: str, nome: str, frame: pd.DataFrame) -> str:
    """Annual totals, weighted yield, top municipalities and the 2000–2025 change."""
    known = frame.dropna(subset=["quantidade_produzida"])
    by_year = known.groupby("ano")["quantidade_produzida"].sum().sort_index()
    producers = (
        frame.assign(positivo=frame["quantidade_produzida"].fillna(0) > 0)
        .groupby("ano")["positivo"]
        .sum()
        .sort_index()
    )
    annual = ", ".join(
        f"{int(cast(int, ano))}: {format_number(float(cast(float, valor)))} t "
        f"({int(cast(int, producers.get(ano, 0)))} municípios)"
        for ano, valor in by_year.items()
    )
    weight = frame["area_colhida"]
    yield_known = frame["rendimento_medio"].notna() & weight.notna() & (weight > 0)
    if bool(yield_known.any()):
        weighted_yield = frame.loc[yield_known, "rendimento_medio"]
        weighted_area = frame.loc[yield_known, "area_colhida"]
        weighted = float((weighted_yield * weighted_area).sum() / weighted_area.sum())
        yield_txt = f"{format_number(weighted, decimals=1)} kg/ha"
    else:
        yield_txt = "n/d"
    recent = known[known["ano"] >= 2021]
    means = recent.groupby("municipio")["quantidade_produzida"].mean()
    ranking = means.sort_values(ascending=False).head(10)
    top_bits = [
        f"{nome_mun} ({format_number(float(valor))} t)" for nome_mun, valor in ranking.items()
    ]
    top = ", ".join(top_bits)
    if len(by_year) >= 2 and float(by_year.iloc[0]) > 0:
        change = float(by_year.iloc[-1]) / float(by_year.iloc[0]) - 1
        change_txt = (
            f"Variação {int(by_year.index[0])}–{int(by_year.index[-1])}: {format_pct(change)}."
        )
    else:
        change_txt = "Variação no período: n/d."
    note = ""
    if slug == "cafe":
        note = " O café total já é a soma de arábica e canephora."
    return (
        f"{nome} em Minas Gerais, 2000–2025. Totais anuais de produção: {annual or 'n/d'}. "
        f"Rendimento médio ponderado pela área colhida: {yield_txt}. "
        f"Maiores médias municipais em 2021–2025: {top or 'n/d'}. {change_txt}{note}"
    )


def cultura_documents(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
) -> list[GeneratedDocument]:
    """One document per crop that has at least one positive year in the state."""
    frame = _frame(session, estado)
    if frame.empty:
        return []
    documents: list[GeneratedDocument] = []
    for slug, group in frame.groupby("cultura_slug"):
        if not bool((group["quantidade_produzida"].fillna(0) > 0).any()):
            continue
        nome = str(group.iloc[0]["cultura_nome"])
        cultura_id = int(group.iloc[0]["cultura_id"])
        documents.append(
            GeneratedDocument(
                municipio_id=None,
                cultura_id=cultura_id,
                conteudo=cultura_text(str(slug), nome, group),
                metadata={"doc_tipo": "cultura_mg", "cultura": nome, "cultura_slug": str(slug)},
                doc_tipo="cultura_mg",
                chave=f"cultura_mg:{slug}",
            )
        )
    return documents
