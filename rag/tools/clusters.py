"""Cluster tools. The latest run is the row with the greatest id, not the UUID."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import Cluster, Cultura, FeaturesMl, Municipio
from ml.prediction.constants import TARGET_ESTADO
from rag.constants import CLUSTER_ALGORITHM
from rag.tools.result import ToolResult


def _latest_run_id(session: Session, cultura_id: int) -> uuid.UUID | None:
    """Return the run_id of the newest K-Means row for this crop."""
    run_id = session.scalar(
        select(Cluster.run_id)
        .where(Cluster.cultura_id == cultura_id, Cluster.algoritmo == CLUSTER_ALGORITHM)
        .order_by(Cluster.id.desc())
        .limit(1)
    )
    return run_id if isinstance(run_id, uuid.UUID) else None


def _assignment(
    session: Session, *, municipio_id: int, cultura_id: int
) -> tuple[Cluster | None, uuid.UUID | None]:
    run_id = _latest_run_id(session, cultura_id)
    if run_id is None:
        return None, None
    row = session.scalar(
        select(Cluster).where(
            Cluster.municipio_id == municipio_id,
            Cluster.cultura_id == cultura_id,
            Cluster.algoritmo == CLUSTER_ALGORITHM,
            Cluster.run_id == run_id,
        )
    )
    return row, run_id


def cluster_of(session: Session, *, municipio_id: int, cultura_id: int) -> ToolResult:
    """Return the K-Means cluster of one municipality and crop."""
    row, run_id = _assignment(session, municipio_id=municipio_id, cultura_id=cultura_id)
    municipio = session.scalar(select(Municipio.nome).where(Municipio.id == municipio_id))
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    proveniencia: dict[str, object] = {
        "tabela": "clusters",
        "algoritmo": CLUSTER_ALGORITHM,
        "run_id": None if run_id is None else str(run_id),
        "municipio_id": municipio_id,
        "cultura_id": cultura_id,
        "n_linhas": 0 if row is None else 1,
    }
    if row is None:
        return ToolResult(
            ferramenta="cluster_of",
            colunas=("municipio", "cultura", "cluster_id", "cluster_nome"),
            linhas=(),
            unidade="",
            proveniencia=proveniencia,
            vazio=True,
            nota="sem agrupamento K-Means para este par",
        )
    return ToolResult(
        ferramenta="cluster_of",
        colunas=("municipio", "cultura", "cluster_id", "cluster_nome"),
        linhas=(
            {
                "municipio": municipio,
                "cultura": cultura,
                "cluster_id": int(row.cluster_id),
                "cluster_nome": row.cluster_nome,
            },
        ),
        unidade="",
        proveniencia=proveniencia,
        vazio=False,
    )


def cluster_peers(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    limite: int = 10,
) -> ToolResult:
    """Return other MG municipalities in the same cluster."""
    row, run_id = _assignment(session, municipio_id=municipio_id, cultura_id=cultura_id)
    if row is None or run_id is None:
        return ToolResult(
            ferramenta="cluster_peers",
            colunas=("municipio", "cluster_nome"),
            linhas=(),
            unidade="",
            proveniencia={"tabela": "clusters", "n_linhas": 0},
            vazio=True,
        )
    peers = session.execute(
        select(Municipio.nome)
        .join(Cluster, Cluster.municipio_id == Municipio.id)
        .where(
            Municipio.estado == TARGET_ESTADO,
            Cluster.cultura_id == cultura_id,
            Cluster.algoritmo == CLUSTER_ALGORITHM,
            Cluster.run_id == run_id,
            Cluster.cluster_id == row.cluster_id,
            Cluster.municipio_id != municipio_id,
        )
        .order_by(Municipio.nome)
        .limit(limite)
    ).all()
    linhas = tuple(
        {"municipio": str(peer.nome), "cluster_nome": row.cluster_nome} for peer in peers
    )
    return ToolResult(
        ferramenta="cluster_peers",
        colunas=("municipio", "cluster_nome"),
        linhas=linhas,
        unidade="",
        proveniencia={
            "tabela": "clusters",
            "algoritmo": CLUSTER_ALGORITHM,
            "run_id": str(run_id),
            "cluster_id": int(row.cluster_id),
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
    )


def cluster_profile(session: Session, *, cultura_id: int, cluster_id: int) -> ToolResult:
    """Mean engineered features of one cluster in the latest K-Means run."""
    run_id = _latest_run_id(session, cultura_id)
    if run_id is None:
        return ToolResult(
            ferramenta="cluster_profile",
            colunas=("cluster_id", "tamanho"),
            linhas=(),
            unidade="",
            proveniencia={"tabela": "clusters", "n_linhas": 0},
            vazio=True,
        )
    nome = session.scalar(
        select(Cluster.cluster_nome).where(
            Cluster.cultura_id == cultura_id,
            Cluster.algoritmo == CLUSTER_ALGORITHM,
            Cluster.run_id == run_id,
            Cluster.cluster_id == cluster_id,
        )
    )
    stats = session.execute(
        select(
            func.count(Cluster.id).label("tamanho"),
            func.avg(FeaturesMl.produtividade_media),
            func.avg(FeaturesMl.cagr),
            func.avg(FeaturesMl.cv),
            func.avg(FeaturesMl.area_media),
            func.avg(FeaturesMl.valor_medio),
        )
        .join(
            FeaturesMl,
            (FeaturesMl.municipio_id == Cluster.municipio_id)
            & (FeaturesMl.cultura_id == Cluster.cultura_id),
            isouter=True,
        )
        .where(
            Cluster.cultura_id == cultura_id,
            Cluster.algoritmo == CLUSTER_ALGORITHM,
            Cluster.run_id == run_id,
            Cluster.cluster_id == cluster_id,
        )
    ).one()
    linha = {
        "cluster_id": cluster_id,
        "cluster_nome": nome,
        "tamanho": int(stats[0] or 0),
        "produtividade_media_kg_ha": None if stats[1] is None else float(stats[1]),
        "cagr": None if stats[2] is None else float(stats[2]),
        "cv": None if stats[3] is None else float(stats[3]),
        "area_media_ha": None if stats[4] is None else float(stats[4]),
        "valor_medio_mil_reais": None if stats[5] is None else float(stats[5]),
    }
    return ToolResult(
        ferramenta="cluster_profile",
        colunas=tuple(linha.keys()),
        linhas=(linha,),
        unidade="",
        proveniencia={
            "tabela": "clusters",
            "algoritmo": CLUSTER_ALGORITHM,
            "run_id": str(run_id),
            "cultura_id": cultura_id,
            "cluster_id": cluster_id,
            "n_linhas": 1,
        },
        vazio=linha["tamanho"] == 0,
        nota="médias de features_ml dos municípios do cluster",
    )
