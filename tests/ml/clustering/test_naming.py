"""Unit tests for cluster naming."""

from __future__ import annotations

import numpy as np

from ml.clustering.constants import CLUSTERING_FEATURE_COLUMNS
from ml.clustering.naming import name_clusters, name_clusters_from_labels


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


def test_name_clusters_from_labels_ignores_noise() -> None:
    """DBSCAN labels get names keyed by real label; noise (-1) is excluded."""
    matrix = _make_centroids(
        [
            [100.0, 0.1, 10.0, 0.2, 5000.0, 1e6],
            [110.0, 0.1, 12.0, 0.2, 5200.0, 1e6],
            [10.0, -0.05, 50.0, 0.8, 100.0, 1e4],
            [12.0, -0.04, 52.0, 0.8, 110.0, 1e4],
            [55.0, 0.0, 30.0, 0.5, 1000.0, 1e5],
        ]
    )
    labels = np.array([0, 0, 1, 1, -1])

    names = name_clusters_from_labels(matrix, labels)

    assert set(names) == {0, 1}
    assert names[0] != names[1]


def test_name_clusters_from_labels_all_noise_returns_empty() -> None:
    """No real clusters yields an empty mapping."""
    matrix = np.ones((3, 6))
    assert name_clusters_from_labels(matrix, np.array([-1, -1, -1])) == {}
