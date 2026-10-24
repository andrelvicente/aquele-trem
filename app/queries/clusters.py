"""Cluster query helpers."""

from __future__ import annotations

import uuid

import pandas as pd
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.constants import TARGET_ESTADO
from db.models import Cluster, Cultura, FeaturesMl, Municipio


def get_culturas(session: Session) -> list[tuple[int, str, str]]:
    """Return all crops as (id, slug, nome_display) tuples."""
    rows = session.execute(
        select(Cultura.id, Cultura.slug, Cultura.nome_display).order_by(Cultura.nome_display)
    ).all()
    return [(int(row.id), str(row.slug), str(row.nome_display)) for row in rows]


def get_latest_run_id(
    session: Session,
    *,
    cultura_slug: str,
    algoritmo: str,
) -> uuid.UUID | None:
    """Return the most recent clustering run_id for a crop and algorithm."""
    row = session.execute(
        select(Cluster.run_id)
        .join(Cultura, Cluster.cultura_id == Cultura.id)
        .where(Cultura.slug == cultura_slug, Cluster.algoritmo == algoritmo)
        .order_by(desc(Cluster.id))
        .limit(1)
    ).scalar_one_or_none()
    return row if row is None else uuid.UUID(str(row))


def get_cluster_run_ids(
    session: Session,
    *,
    cultura_slug: str,
    algoritmo: str,
) -> list[uuid.UUID]:
    """Return distinct run_ids for a crop and algorithm, newest first."""
    rows = session.execute(
        select(Cluster.run_id)
        .join(Cultura, Cluster.cultura_id == Cultura.id)
        .where(Cultura.slug == cultura_slug, Cluster.algoritmo == algoritmo)
        .group_by(Cluster.run_id)
        .order_by(desc(func.max(Cluster.id)))
    ).all()
    return [uuid.UUID(str(row.run_id)) for row in rows]


def get_clusters_mg(
    session: Session,
    *,
    cultura_slug: str,
    algoritmo: str,
    run_id: uuid.UUID | None = None,
) -> pd.DataFrame:
    """Return MG cluster assignments joined with municipality names."""
    resolved_run_id = run_id or get_latest_run_id(
        session,
        cultura_slug=cultura_slug,
        algoritmo=algoritmo,
    )
    if resolved_run_id is None:
        return pd.DataFrame(
            columns=[
                "municipio_id",
                "municipio",
                "cultura_slug",
                "cultura",
                "algoritmo",
                "cluster_id",
                "cluster_nome",
                "run_id",
            ]
        )

    rows = session.execute(
        select(
            Cluster.municipio_id,
            Municipio.nome.label("municipio"),
            Cultura.slug.label("cultura_slug"),
            Cultura.nome_display.label("cultura"),
            Cluster.algoritmo,
            Cluster.cluster_id,
            Cluster.cluster_nome,
            Cluster.run_id,
        )
        .join(Municipio, Cluster.municipio_id == Municipio.id)
        .join(Cultura, Cluster.cultura_id == Cultura.id)
        .where(
            Municipio.estado == TARGET_ESTADO,
            Cultura.slug == cultura_slug,
            Cluster.algoritmo == algoritmo,
            Cluster.run_id == resolved_run_id,
        )
        .order_by(Municipio.nome)
    ).all()
    return pd.DataFrame(
        rows,
        columns=[
            "municipio_id",
            "municipio",
            "cultura_slug",
            "cultura",
            "algoritmo",
            "cluster_id",
            "cluster_nome",
            "run_id",
        ],
    )


def get_clusters_with_features(
    session: Session,
    *,
    cultura_slug: str,
    algoritmo: str,
    run_id: uuid.UUID | None = None,
) -> pd.DataFrame:
    """Return cluster assignments with ML features for the clusters table view."""
    resolved_run_id = run_id or get_latest_run_id(
        session,
        cultura_slug=cultura_slug,
        algoritmo=algoritmo,
    )
    if resolved_run_id is None:
        return pd.DataFrame()

    rows = session.execute(
        select(
            Municipio.nome.label("municipio"),
            Cluster.cluster_id,
            Cluster.cluster_nome,
            FeaturesMl.produtividade_media,
            FeaturesMl.cagr,
            FeaturesMl.volatilidade,
            FeaturesMl.cv,
            FeaturesMl.area_media,
            FeaturesMl.valor_medio,
        )
        .join(Municipio, Cluster.municipio_id == Municipio.id)
        .join(Cultura, Cluster.cultura_id == Cultura.id)
        .outerjoin(
            FeaturesMl,
            (FeaturesMl.municipio_id == Cluster.municipio_id)
            & (FeaturesMl.cultura_id == Cluster.cultura_id),
        )
        .where(
            Municipio.estado == TARGET_ESTADO,
            Cultura.slug == cultura_slug,
            Cluster.algoritmo == algoritmo,
            Cluster.run_id == resolved_run_id,
        )
        .order_by(Cluster.cluster_id, Municipio.nome)
    ).all()
    return pd.DataFrame(
        rows,
        columns=[
            "municipio",
            "cluster_id",
            "cluster_nome",
            "produtividade_media",
            "cagr",
            "volatilidade",
            "cv",
            "area_media",
            "valor_medio",
        ],
    )


def count_clusters(
    session: Session,
    *,
    cultura_slug: str,
    algoritmo: str,
    run_id: uuid.UUID,
) -> int:
    """Return the number of distinct clusters in a run."""
    value = session.execute(
        select(func.count(func.distinct(Cluster.cluster_id)))
        .join(Cultura, Cluster.cultura_id == Cultura.id)
        .where(
            Cultura.slug == cultura_slug,
            Cluster.algoritmo == algoritmo,
            Cluster.run_id == run_id,
        )
    ).scalar_one()
    return int(value)
