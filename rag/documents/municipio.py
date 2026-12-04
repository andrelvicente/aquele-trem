"""One document per Minas Gerais municipality, across the crops it produces."""

from __future__ import annotations

from typing import cast

import pandas as pd
from sqlalchemy.orm import Session

from ml.prediction.constants import TARGET_ESTADO
from rag.answer.format import format_number, format_pct
from rag.documents.generator import (
    GeneratedDocument,
    _to_float,
    read_cluster_assignments,
    read_features,
    read_producao_summary,
)


def municipio_text(nome: str, crops: pd.DataFrame) -> str:
    """Summarize the crops of one municipality."""
    linhas = []
    valor_total = float(crops["valor_medio"].fillna(0).sum())
    for _, row in crops.iterrows():
        valor = _to_float(row.get("valor_medio")) or 0.0
        share = (valor / valor_total) if valor_total else None
        cluster = row.get("cluster_nome")
        cluster_txt = str(cluster) if pd.notna(cluster) else "sem cluster"
        linhas.append(
            f"{row['cultura_nome']} (valor médio {format_number(valor)} mil R$, "
            f"participação {format_pct(share)}, cluster {cluster_txt})"
        )
    by_valor = crops.sort_values("valor_medio", ascending=False).iloc[0]
    by_area = crops.sort_values("area_media", ascending=False).iloc[0]
    return (
        f"{nome} (MG). Culturas com produção: {', '.join(linhas)}. "
        f"Cultura dominante por valor: {by_valor['cultura_nome']}. "
        f"Cultura dominante por área média plantada: {by_area['cultura_nome']}."
    )


def municipio_documents(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
) -> list[GeneratedDocument]:
    """Build one document for each municipality that has at least one productive pair."""
    summary = read_producao_summary(session, estado=estado)
    if summary.empty:
        return []
    merged = summary.merge(
        read_features(session, estado=estado),
        on=["municipio_id", "cultura_id"],
        how="left",
    )
    merged = merged.merge(
        read_cluster_assignments(session, estado=estado),
        on=["municipio_id", "cultura_id"],
        how="left",
    )
    documents: list[GeneratedDocument] = []
    for municipio_id, crops in merged.groupby("municipio_id"):
        nome = str(crops.iloc[0]["municipio"])
        documents.append(
            GeneratedDocument(
                municipio_id=int(cast(int, municipio_id)),
                cultura_id=None,
                conteudo=municipio_text(nome, crops),
                metadata={
                    "doc_tipo": "municipio",
                    "municipio": nome,
                    "estado": str(crops.iloc[0]["estado"]),
                },
                doc_tipo="municipio",
                chave=f"municipio:{int(cast(int, municipio_id))}",
            )
        )
    return documents
