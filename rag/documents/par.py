"""Pair documents: productive pairs and pairs with no positive production."""

from __future__ import annotations

from typing import cast

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cultura, Municipio, ProducaoAgricola
from ml.prediction.constants import TARGET_ESTADO
from rag.answer.format import format_number
from rag.documents.generator import (
    GeneratedDocument,
    _to_float,
    build_document_metadata,
    build_document_text,
    read_cluster_assignments,
    read_features,
    read_forecasts,
    read_pairs_without_production,
    read_producao_summary,
)


def _yearly(session: Session, estado: str) -> pd.DataFrame:
    rows = session.execute(
        select(
            ProducaoAgricola.municipio_id,
            ProducaoAgricola.cultura_id,
            ProducaoAgricola.ano,
            ProducaoAgricola.quantidade_produzida,
            ProducaoAgricola.area_plantada,
            ProducaoAgricola.area_colhida,
            ProducaoAgricola.rendimento_medio,
            ProducaoAgricola.valor_producao,
        )
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == estado)
    ).all()
    columns = [
        "municipio_id",
        "cultura_id",
        "ano",
        "quantidade_produzida",
        "area_plantada",
        "area_colhida",
        "rendimento_medio",
        "valor_producao",
    ]
    frame = pd.DataFrame(rows, columns=columns)
    for column in columns[3:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def _mean(series: pd.Series) -> float | None:
    known = series.dropna()
    if known.empty:
        return None
    return float(known.mean())


def _extra(group: pd.DataFrame, peers: str, rank: float | None, total: float | None) -> str:
    """Five-variable snapshot, best and worst year, rank and cluster peers."""
    parts: list[str] = []
    labels = (
        ("quantidade_produzida", "produção", "t"),
        ("area_plantada", "área plantada", "ha"),
        ("area_colhida", "área colhida", "ha"),
        ("rendimento_medio", "rendimento", "kg/ha"),
        ("valor_producao", "valor", "mil R$"),
    )
    bits = []
    for column, label, unit in labels:
        bits.append(f"{label} {_format_or_nd(_mean(group[column]))} {unit}")
    parts.append("Médias: " + "; ".join(bits) + ".")

    quantity = group.dropna(subset=["quantidade_produzida"])
    if not quantity.empty:
        best = quantity.loc[cast(int, quantity["quantidade_produzida"].idxmax())]
        worst = quantity.loc[cast(int, quantity["quantidade_produzida"].idxmin())]
        last = quantity.sort_values("ano").iloc[-1]
        best_t = format_number(float(cast(float, best["quantidade_produzida"])))
        worst_t = format_number(float(cast(float, worst["quantidade_produzida"])))
        last_t = format_number(float(cast(float, last["quantidade_produzida"])))
        parts.append(
            f"Melhor ano {int(cast(int, best['ano']))} ({best_t} t); "
            f"pior ano {int(cast(int, worst['ano']))} ({worst_t} t); "
            f"último valor {int(cast(int, last['ano']))}: {last_t} t."
        )
        tail = quantity.sort_values("ano").tail(5)
        recent = ", ".join(
            f"{int(cast(int, item.ano))} "
            f"{format_number(float(cast(float, item.quantidade_produzida)))} t"
            for item in tail.itertuples()
        )
        parts.append(f"Últimos anos: {recent}.")

    planted = group["area_plantada"]
    harvested = group["area_colhida"]
    ratio = (harvested / planted).where((planted > 0) & harvested.notna())
    if bool(ratio.notna().any()):
        ratio_txt = format_number(float(ratio.mean()), decimals=2)
        parts.append(f"Razão média área colhida/plantada: {ratio_txt}.")
    if rank is not None and total is not None and total > 0:
        parts.append(f"Posição em MG pela produção média: {int(rank)} de {int(total)} municípios.")
    if peers:
        parts.append(f"Outros municípios do mesmo cluster: {peers}.")
    return " ".join(parts)


def _format_or_nd(value: float | None) -> str:
    return format_number(value)


def pair_documents(session: Session, *, estado: str = TARGET_ESTADO) -> list[GeneratedDocument]:
    """One enriched document per municipality-crop pair with positive production."""
    summary = read_producao_summary(session, estado=estado)
    if summary.empty:
        return []
    features = read_features(session, estado=estado)
    merged = summary.merge(features, on=["municipio_id", "cultura_id"], how="left")
    merged = merged.merge(
        read_cluster_assignments(session, estado=estado),
        on=["municipio_id", "cultura_id"],
        how="left",
    )
    forecasts = read_forecasts(session, estado=estado)
    merged = merged.merge(forecasts, on=["municipio_id", "cultura_id"], how="left")
    ranks = merged.groupby("cultura_id")["producao_media"].rank(ascending=False, method="min")
    merged["rank_mg"] = ranks
    merged["n_mg"] = merged.groupby("cultura_id")["producao_media"].transform("count")

    peer_map: dict[tuple[int, int], str] = {}
    if "cluster_id" in merged.columns:
        for _, group in merged.dropna(subset=["cluster_id"]).groupby(["cultura_id", "cluster_id"]):
            members = [str(name) for name in group["municipio"].tolist()]
            for _, row in group.iterrows():
                others = [name for name in members if name != str(row["municipio"])][:3]
                peer_map[
                    (int(cast(int, row["municipio_id"])), int(cast(int, row["cultura_id"])))
                ] = ", ".join(others)

    yearly = _yearly(session, estado)
    grouped = {
        (int(cast(int, key[0])), int(cast(int, key[1]))): group
        for key, group in yearly.groupby(["municipio_id", "cultura_id"])
    }

    documents: list[GeneratedDocument] = []
    for _, row in merged.iterrows():
        key = (int(row["municipio_id"]), int(row["cultura_id"]))
        group = grouped.get(key, pd.DataFrame(columns=yearly.columns))
        rank = _to_float(row.get("rank_mg"))
        total = _to_float(row.get("n_mg"))
        extra = _extra(group, peer_map.get(key, ""), rank, total) if not group.empty else ""
        metadata = build_document_metadata(row)
        metadata["pares"] = peer_map.get(key, "")
        documents.append(
            GeneratedDocument(
                municipio_id=key[0],
                cultura_id=key[1],
                conteudo=f"{build_document_text(row)} {extra}".strip(),
                metadata=metadata,
                doc_tipo="par",
                chave=f"par:{key[0]}:{key[1]}",
            )
        )
    return documents


def empty_pair_text(row: pd.Series) -> str:
    """State that the pair has no positive production, separating zero from null."""
    return (
        f"{row['municipio']} (MG) não registra produção de {row['cultura_nome']} "
        f"entre {int(row['ano_min'])} e {int(row['ano_max'])} "
        f"(valores zero em {int(row['anos_zero'])} anos; "
        f"dado não disponível em {int(row['anos_nulos'])} anos)."
    )


def empty_pair_documents(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
) -> list[GeneratedDocument]:
    """One document per pair that never records positive production."""
    frame = read_pairs_without_production(session, estado=estado)
    documents: list[GeneratedDocument] = []
    for _, row in frame.iterrows():
        municipio_id = int(row["municipio_id"])
        cultura_id = int(row["cultura_id"])
        documents.append(
            GeneratedDocument(
                municipio_id=municipio_id,
                cultura_id=cultura_id,
                conteudo=empty_pair_text(row),
                metadata={
                    "doc_tipo": "par_sem_producao",
                    "municipio": str(row["municipio"]),
                    "estado": str(row["estado"]),
                    "cultura": str(row["cultura_nome"]),
                    "cultura_slug": str(row["cultura_slug"]),
                    "anos_zero": int(row["anos_zero"]),
                    "anos_nulos": int(row["anos_nulos"]),
                },
                doc_tipo="par_sem_producao",
                chave=f"par:{municipio_id}:{cultura_id}",
            )
        )
    return documents
