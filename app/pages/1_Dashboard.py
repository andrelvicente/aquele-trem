"""Dashboard page: MG map colored by agricultural cluster."""

from __future__ import annotations

import uuid
from typing import Any

import folium
import pandas as pd
import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import streamlit as st
from streamlit_folium import st_folium

from app.constants import ALGO_DBSCAN, ALGO_KMEANS, ALGO_LABELS, FRAME_CACHE_TTL
from app.database import get_cached_engine
from app.geo import cached_cluster_geojson, load_mg_geojson, load_mg_localidades
from app.queries.clusters import get_cluster_run_ids, get_clusters_mg, get_culturas
from db.session import get_session

st.set_page_config(page_title="Dashboard — Aquele Trem", layout="wide")
st.title("Dashboard")
st.caption("Mapa de Minas Gerais colorido por cluster agrícola.")


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_culturas() -> list[tuple[int, str, str]]:
    with get_session(get_cached_engine()) as session:
        return get_culturas(session)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_clusters(cultura_slug: str, algoritmo: str, run_id: str) -> pd.DataFrame:
    with get_session(get_cached_engine()) as session:
        return get_clusters_mg(
            session,
            cultura_slug=cultura_slug,
            algoritmo=algoritmo,
            run_id=uuid.UUID(run_id),
        )


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_run_ids(cultura_slug: str, algoritmo: str) -> list[str]:
    with get_session(get_cached_engine()) as session:
        run_ids = get_cluster_run_ids(session, cultura_slug=cultura_slug, algoritmo=algoritmo)
    return [str(item) for item in run_ids]


def _cluster_palette(cluster_ids: list[int]) -> dict[int, str]:
    """Assign stable colors to cluster ids."""
    colors = [
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
        "#17becf",
    ]
    unique_ids = sorted(set(cluster_ids))
    return {cluster_id: colors[index % len(colors)] for index, cluster_id in enumerate(unique_ids)}


def _build_cluster_map(enriched_geojson: dict[str, Any], clusters: pd.DataFrame) -> folium.Map:
    """Build a Folium map with municipality polygons colored by cluster."""
    # OpenStreetMap tiles need no API key (CARTO basemaps now require one).
    mg_map = folium.Map(location=[-18.5, -44.5], zoom_start=6, tiles="OpenStreetMap")
    cluster_ids = [int(value) for value in clusters["cluster_id"].dropna().tolist()]
    palette = _cluster_palette(cluster_ids)

    def style_function(feature: dict[str, Any]) -> dict[str, Any]:
        properties = feature.get("properties") or {}
        cluster_id = properties.get("cluster_id")
        if cluster_id is None:
            return {"fillColor": "#cccccc", "color": "#666666", "weight": 0.5, "fillOpacity": 0.35}
        color = palette.get(int(cluster_id), "#cccccc")
        return {"fillColor": color, "color": "#444444", "weight": 0.6, "fillOpacity": 0.65}

    folium.GeoJson(
        enriched_geojson,
        style_function=style_function,
        tooltip=folium.GeoJsonTooltip(
            fields=["municipio", "cluster_nome", "algoritmo"],
            aliases=["Município", "Cluster", "Algoritmo"],
            localize=True,
        ),
    ).add_to(mg_map)

    return mg_map


def _cluster_legend(clusters: pd.DataFrame, palette: dict[int, str]) -> list[tuple[str, str]]:
    """Build legend entries as (color, label) pairs."""
    entries: list[tuple[str, str]] = []
    for cluster_id in sorted(palette):
        nome = (
            clusters.loc[clusters["cluster_id"] == cluster_id, "cluster_nome"]
            .dropna()
            .head(1)
            .tolist()
        )
        label = nome[0] if nome else f"Cluster {cluster_id}"
        entries.append((palette[cluster_id], label))
    return entries


culturas = _load_culturas()
if not culturas:
    st.warning(
        "Nenhuma cultura encontrada. Execute os pipelines CP1–CP4 antes de usar o dashboard."
    )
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
        st.warning("Nenhum resultado de clustering encontrado para os filtros selecionados.")
        st.stop()
    run_id = st.selectbox("Execução (run_id)", options=run_ids, index=0)

clusters = _load_clusters(cultura_slug, algoritmo, run_id)
if clusters.empty:
    st.warning("Nenhum município clusterizado para os filtros selecionados.")
    st.stop()

geojson = load_mg_geojson()
codarea_to_name = load_mg_localidades()
enriched = cached_cluster_geojson(
    cultura_slug,
    algoritmo,
    run_id,
    geojson,
    clusters,
    codarea_to_name,
)
cluster_map = _build_cluster_map(enriched, clusters)
palette = _cluster_palette([int(value) for value in clusters["cluster_id"].dropna().tolist()])
legend = _cluster_legend(clusters, palette)

matched = clusters["municipio"].nunique()
st.metric("Municípios clusterizados", matched)
st_folium(cluster_map, use_container_width=True, returned_objects=[])

if legend:
    legend_cols = st.columns(min(len(legend), 4))
    for index, (color, label) in enumerate(legend):
        with legend_cols[index % len(legend_cols)]:
            st.markdown(
                f"<span style='color:{color};font-size:1.2em;'>&#9632;</span> {label}",
                unsafe_allow_html=True,
            )

with st.expander("Dados do mapa"):
    st.dataframe(clusters, use_container_width=True, hide_index=True)
