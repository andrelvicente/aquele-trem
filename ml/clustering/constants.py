"""Clustering constants for CP4."""

from __future__ import annotations

from pathlib import Path
from typing import Final

from ml.features.compute import FEATURE_COLUMNS

# Re-export feature columns used as clustering input.
CLUSTERING_FEATURE_COLUMNS: Final[tuple[str, ...]] = FEATURE_COLUMNS

# Sensitivity run: productivity, growth, and relative dispersion. Scale stays out.
RELATIVE_FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    "produtividade_media",
    "cagr",
    "cv",
)

# K-Means hyperparameter search range.
K_MIN: Final[int] = 2
K_MAX: Final[int] = 10

# DBSCAN grid search on scaled features.
DBSCAN_EPS_GRID: Final[tuple[float, ...]] = (0.3, 0.5, 0.7, 1.0, 1.5, 2.0)
DBSCAN_MIN_SAMPLES_GRID: Final[tuple[int, ...]] = (3, 5, 10)
DBSCAN_MAX_NOISE_FRACTION: Final[float] = 0.15

# Warn when more than this fraction of municipalities lack complete features.
COVERAGE_WARNING_THRESHOLD: Final[float] = 0.50

# PCA diagnostics: PC1 above this fraction suggests scale-dominated feature space.
PCA_MULTICOLLINEARITY_PC1_THRESHOLD: Final[float] = 0.60

# K values within this factor of max Silhouette are reported as plateau candidates.
SILHOUETTE_PLATEAU_FACTOR: Final[float] = 0.95

# Geographic scope: analytical focus on Minas Gerais.
TARGET_ESTADO: Final[str] = "MG"

# Algorithm identifiers persisted in clusters.algoritmo.
ALGO_KMEANS: Final[str] = "kmeans"
ALGO_DBSCAN: Final[str] = "dbscan"

# Visualization and report output directory (gitignored).
OUTPUT_DIR: Final[Path] = Path("data/processed/clustering")

# t-SNE minimum sample size; perplexity capped at n - 1.
TSNE_MIN_SAMPLES: Final[int] = 10
TSNE_DEFAULT_PERPLEXITY: Final[int] = 30

# Human-readable feature labels for cluster naming.
FEATURE_LABELS: Final[dict[str, str]] = {
    "produtividade_media": "produtividade",
    "cagr": "crescimento",
    "volatilidade": "volatilidade",
    "cv": "instabilidade",
    "area_media": "escala",
    "valor_medio": "valor",
}

LEVEL_LABELS: Final[dict[str, str]] = {
    "high": "Alta",
    "low": "Baixa",
    "mid": "Média",
}
