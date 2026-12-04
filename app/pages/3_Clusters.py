"""Clusters page: tabular view of cluster assignments and features."""

from __future__ import annotations

import json
import uuid
from typing import Any

import pandas as pd
import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import streamlit as st

from app.constants import (
    ALGO_DBSCAN,
    ALGO_KMEANS,
    ALGO_LABELS,
    CLUSTERING_REPORT_PATH,
    FRAME_CACHE_TTL,
)
from app.database import get_cached_engine
from app.queries.clusters import (
    count_clusters,
    get_cluster_run_ids,
    get_clusters_with_features,
    get_culturas,
)
from db.session import get_session

st.set_page_config(page_title="Clusters — Aquele Trem", layout="wide")
st.title("Clusters")
st.caption("Tabela de municípios agrupados por perfil agrícola e features de ML.")


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_culturas() -> list[tuple[int, str, str]]:
    with get_session(get_cached_engine()) as session:
        return get_culturas(session)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_run_ids(cultura_slug: str, algoritmo: str) -> list[str]:
    with get_session(get_cached_engine()) as session:
        run_ids = get_cluster_run_ids(session, cultura_slug=cultura_slug, algoritmo=algoritmo)
    return [str(item) for item in run_ids]


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_clusters_table(cultura_slug: str, algoritmo: str, run_id: str) -> pd.DataFrame:
    with get_session(get_cached_engine()) as session:
        return get_clusters_with_features(
            session,
            cultura_slug=cultura_slug,
            algoritmo=algoritmo,
            run_id=uuid.UUID(run_id),
        )


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_cluster_count(cultura_slug: str, algoritmo: str, run_id: str) -> int:
    with get_session(get_cached_engine()) as session:
        return count_clusters(
            session,
            cultura_slug=cultura_slug,
            algoritmo=algoritmo,
            run_id=uuid.UUID(run_id),
        )


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_clustering_report() -> dict[str, Any]:
    if not CLUSTERING_REPORT_PATH.exists():
        return {}
    with CLUSTERING_REPORT_PATH.open(encoding="utf-8") as handle:
        loaded = json.load(handle)
    return loaded if isinstance(loaded, dict) else {}


def _silhouette_from_report(
    report: dict[str, Any],
    *,
    cultura_slug: str,
    algoritmo: str,
) -> float | None:
    """Extract silhouette score from archived clustering report."""
    cultura_data = report.get("culturas", {}).get(cultura_slug, {})
    algo_data = cultura_data.get(algoritmo, {})
    silhouette = algo_data.get("silhouette")
    return float(silhouette) if silhouette is not None else None


culturas = _load_culturas()
if not culturas:
    st.warning("Nenhuma cultura encontrada. Execute os pipelines CP1–CP4.")
    st.stop()

cultura_labels = {slug: display for _, slug, display in culturas}
cultura_slugs = [slug for _, slug, _ in culturas]

with st.sidebar:
    st.header("Filtros")
    cultura_slug = st.selectbox(
        "Cultura",
        options=cultura_slugs,
        format_func=lambda slug: cultura_labels[slug],
    )
    algoritmo = st.selectbox(
        "Algoritmo",
        options=[ALGO_KMEANS, ALGO_DBSCAN],
        format_func=lambda value: ALGO_LABELS[value],
    )
    run_ids = _load_run_ids(cultura_slug, algoritmo)
    if not run_ids:
        st.warning("Nenhum resultado de clustering encontrado.")
        st.stop()
    run_id = st.selectbox("Execução (run_id)", options=run_ids, index=0)

table = _load_clusters_table(cultura_slug, algoritmo, run_id)
if table.empty:
    st.warning("Nenhum dado de cluster para os filtros selecionados.")
    st.stop()

report = _load_clustering_report()
silhouette = _silhouette_from_report(report, cultura_slug=cultura_slug, algoritmo=algoritmo)
cluster_count = _load_cluster_count(cultura_slug, algoritmo, run_id)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Municípios", len(table))
with col2:
    st.metric("Clusters distintos", cluster_count)
with col3:
    st.metric("Silhouette (CP4)", f"{silhouette:.3f}" if silhouette is not None else "N/D")

display_table = table.rename(
    columns={
        "municipio": "Município",
        "cluster_id": "Cluster ID",
        "cluster_nome": "Nome do cluster",
        "produtividade_media": "Produtividade média",
        "cagr": "CAGR",
        "volatilidade": "Volatilidade",
        "cv": "CV",
        "area_media": "Área média",
        "valor_medio": "Valor médio",
    }
)
st.dataframe(display_table, use_container_width=True, hide_index=True)

with st.expander("Resumo por cluster"):
    summary = (
        table.groupby(["cluster_id", "cluster_nome"], dropna=False)
        .agg(
            municipios=("municipio", "count"),
            produtividade_media=("produtividade_media", "mean"),
            cagr=("cagr", "mean"),
            area_media=("area_media", "mean"),
        )
        .reset_index()
        .rename(
            columns={
                "cluster_id": "Cluster ID",
                "cluster_nome": "Nome do cluster",
                "municipios": "Nº municípios",
                "produtividade_media": "Produtividade média",
                "cagr": "CAGR médio",
                "area_media": "Área média",
            }
        )
    )
    st.dataframe(summary, use_container_width=True, hide_index=True)
