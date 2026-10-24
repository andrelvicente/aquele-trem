"""One document per K-Means cluster of the latest run."""

from __future__ import annotations

from typing import cast

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cluster, Cultura, FeaturesMl, Municipio
from ml.prediction.constants import TARGET_ESTADO
from rag.answer.format import format_number, format_pct
from rag.constants import CLUSTER_ALGORITHM
from rag.documents.generator import GeneratedDocument, _latest_run_id, _to_float


def _profile_bits(group: pd.DataFrame) -> str:
    cagr = _to_float(group["cagr"].mean()) if "cagr" in group else None
    cv = _to_float(group["cv"].mean()) if "cv" in group else None
    produtividade = (
        _to_float(group["produtividade_media"].mean()) if "produtividade_media" in group else None
    )
    return (
        f"CAGR médio {format_pct(cagr)}, CV médio {format_number(cv, decimals=2)}, "
        f"produtividade média {format_number(produtividade, decimals=1)} kg/ha"
    )


def cluster_documents(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
) -> list[GeneratedDocument]:
    """Profile each cluster of the latest K-Means run."""
    run_id = _latest_run_id(session, Cluster)
    if run_id is None:
        return []
    rows = session.execute(
        select(
            Cluster.cultura_id,
            Cluster.cluster_id,
            Cluster.cluster_nome,
            Cultura.slug,
            Cultura.nome_display,
            Municipio.nome,
            FeaturesMl.cagr,
            FeaturesMl.cv,
            FeaturesMl.produtividade_media,
        )
        .join(Municipio, Cluster.municipio_id == Municipio.id)
        .join(Cultura, Cluster.cultura_id == Cultura.id)
        .join(
            FeaturesMl,
            (FeaturesMl.municipio_id == Cluster.municipio_id)
            & (FeaturesMl.cultura_id == Cluster.cultura_id),
            isouter=True,
        )
        .where(
            Municipio.estado == estado,
            Cluster.algoritmo == CLUSTER_ALGORITHM,
            Cluster.run_id == run_id,
        )
    ).all()
    frame = pd.DataFrame(rows)
    if frame.empty:
        return []
    documents: list[GeneratedDocument] = []
    grouped = frame.groupby(["slug", "cluster_id"])
    for (slug_key, cluster_key), group in grouped:
        slug = str(slug_key)
        cluster_id = int(cast(int, cluster_key))
        nome = group.iloc[0]["cluster_nome"]
        label = str(nome) if pd.notna(nome) else f"cluster {cluster_id}"
        examples = ", ".join(str(item) for item in group["nome"].head(5).tolist())
        text = (
            f"Cluster {label} de {group.iloc[0]['nome_display']} em Minas Gerais "
            f"({CLUSTER_ALGORITHM}). Tamanho: {len(group)} municípios. "
            f"Perfil: {_profile_bits(group)}. Exemplos: {examples}. "
            f"Execução {run_id}."
        )
        documents.append(
            GeneratedDocument(
                municipio_id=None,
                cultura_id=None,
                conteudo=text,
                metadata={
                    "doc_tipo": "cluster",
                    "cultura_slug": slug,
                    "cluster_id": cluster_id,
                    "cluster_nome": label,
                    "run_id": str(run_id),
                },
                doc_tipo="cluster",
                chave=f"cluster:{CLUSTER_ALGORITHM}:{slug}:{cluster_id}",
            )
        )
    return documents
