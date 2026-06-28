"""Unit tests for cluster naming."""

from __future__ import annotations

import numpy as np

from ml.clustering.constants import CLUSTERING_FEATURE_COLUMNS
from ml.clustering.naming import name_clusters


def _make_centroids(rows: list[list[float]]) -> np.ndarray:
    return np.array(rows, dtype=float)


def test_name_clusters_produces_distinct_labels() -> None:
    """Distinct centroid profiles should receive different names."""
    # Columns: produtividade, cagr, volatilidade, cv, area, valor
    centroids = _make_centroids(
        [
            [100.0, 0.1, 10.0, 0.2, 5000.0, 1e6],  # high produtividade + escala
            [10.0, -0.05, 50.0, 0.8, 100.0, 1e4],  # low produtividade + escala
            [50.0, 0.2, 20.0, 0.4, 2000.0, 5e5],  # mid profile
        ]
    )

    names = name_clusters(centroids, CLUSTERING_FEATURE_COLUMNS)

    assert len(names) == 3
    assert len(set(names.values())) == 3
    assert all(" / " in name for name in names.values())


def test_name_clusters_is_deterministic() -> None:
    """Naming should be reproducible for the same centroids."""
    centroids = _make_centroids(
        [
            [80.0, 0.05, 15.0, 0.3, 3000.0, 8e5],
            [20.0, 0.15, 25.0, 0.5, 500.0, 2e5],
        ]
    )

    first = name_clusters(centroids, CLUSTERING_FEATURE_COLUMNS)
    second = name_clusters(centroids, CLUSTERING_FEATURE_COLUMNS)

    assert first == second


def test_name_clusters_empty_returns_empty() -> None:
    """Empty centroid array should return an empty mapping."""
    assert name_clusters(np.empty((0, 6))) == {}
