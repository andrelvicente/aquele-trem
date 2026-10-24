"""Shared constants for the Streamlit dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Final

from ml.clustering.constants import ALGO_DBSCAN, ALGO_KMEANS, TARGET_ESTADO
from ml.prediction.constants import MODELS, TARGET_VARIABLE, TRAIN_CUTOFF_YEAR

MG_GEOJSON_PATH: Final[Path] = Path("data/processed/mg_geo.geojson")
MG_GEOJSON_URL: Final[str] = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/estados/31"
    "?formato=application/vnd.geo+json&intrarregiao=municipio"
)
MG_LOCALIDADES_URL: Final[str] = (
    "https://servicodados.ibge.gov.br/api/v1/localidades/estados/31/municipios"
)
MG_LOCALIDADES_PATH: Final[Path] = Path("data/processed/mg_localidades.json")

PRODUCAO_VARIABLES: Final[dict[str, str]] = {
    "quantidade_produzida": "Quantidade produzida (t)",
    "area_plantada": "Área plantada (ha)",
    "area_colhida": "Área colhida (ha)",
    "rendimento_medio": "Rendimento médio (kg/ha)",
    "valor_producao": "Valor da produção (mil R$)",
}

MODEL_LABELS: Final[dict[str, str]] = {
    "linear_regression": "Regressão linear",
    "xgboost": "XGBoost",
    "ridge": "Ridge",
    "persistence": "Persistência (t-1)",
    "linear_within": "Linear within",
}

ALGO_LABELS: Final[dict[str, str]] = {
    ALGO_KMEANS: "K-Means",
    ALGO_DBSCAN: "DBSCAN",
}

# Cached query frames expire so a new clustering run can show up without a restart.
FRAME_CACHE_TTL: Final = 300

CLUSTERING_REPORT_PATH: Final[Path] = Path("docs/cp4-clustering/results-v2/report.json")

__all__ = [
    "ALGO_DBSCAN",
    "ALGO_KMEANS",
    "ALGO_LABELS",
    "CLUSTERING_REPORT_PATH",
    "MG_GEOJSON_PATH",
    "MG_GEOJSON_URL",
    "MG_LOCALIDADES_PATH",
    "MG_LOCALIDADES_URL",
    "MODELS",
    "MODEL_LABELS",
    "PRODUCAO_VARIABLES",
    "TARGET_ESTADO",
    "TARGET_VARIABLE",
    "TRAIN_CUTOFF_YEAR",
]
