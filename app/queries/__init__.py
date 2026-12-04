"""Database query helpers for the Streamlit dashboard."""

from app.queries.clusters import (
    get_cluster_run_ids,
    get_clusters_mg,
    get_clusters_with_features,
    get_culturas,
    get_latest_run_id,
)
from app.queries.municipios import get_municipios_mg
from app.queries.predicoes import get_modelos_disponiveis, get_predicoes
from app.queries.producao import (
    get_anos_disponiveis,
    get_anos_predominante,
    get_cultura_predominante,
    get_producao_mapa,
    get_serie_historica,
)

__all__ = [
    "get_anos_disponiveis",
    "get_anos_predominante",
    "get_cultura_predominante",
    "get_cluster_run_ids",
    "get_clusters_mg",
    "get_clusters_with_features",
    "get_culturas",
    "get_latest_run_id",
    "get_modelos_disponiveis",
    "get_municipios_mg",
    "get_predicoes",
    "get_producao_mapa",
    "get_serie_historica",
]
