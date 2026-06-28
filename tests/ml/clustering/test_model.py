"""Unit tests for clustering models."""

from __future__ import annotations

import numpy as np

from ml.clustering.model import fit_dbscan, fit_kmeans, select_k_kmeans
from ml.constants import RANDOM_STATE


def _make_blobs(n_per_cluster: int = 40, separation: float = 8.0) -> np.ndarray:
    """Generate three well-separated Gaussian blobs in 2D."""
    rng = np.random.default_rng(RANDOM_STATE)
    centers = [
        rng.normal(loc=0.0, scale=0.3, size=(n_per_cluster, 2)),
        rng.normal(loc=separation, scale=0.3, size=(n_per_cluster, 2)),
        rng.normal(loc=separation * 2, scale=0.3, size=(n_per_cluster, 2)),
    ]
    return np.vstack(centers)


def test_select_k_kmeans_finds_three_clusters() -> None:
    """Synthetic 3-blob data should select K=3."""
    matrix = _make_blobs()

    selection = select_k_kmeans(matrix)

    assert selection.k == 3
    assert len(selection.inertia_curve) == 9  # K_MIN..K_MAX
    assert 3 in selection.silhouette_curve


def test_fit_kmeans_is_reproducible() -> None:
    """K-Means labels should be identical across runs with fixed random_state."""
    matrix = _make_blobs()

    first = fit_kmeans(matrix)
    second = fit_kmeans(matrix)

    assert first.selection.k == second.selection.k
    np.testing.assert_array_equal(first.labels, second.labels)


def test_fit_kmeans_returns_correct_shape() -> None:
    """Centroids and labels should match n_samples and chosen K."""
    matrix = _make_blobs(n_per_cluster=30)

    result = fit_kmeans(matrix)

    assert len(result.labels) == len(matrix)
    assert result.centroids_scaled.shape == (result.selection.k, matrix.shape[1])


def test_fit_dbscan_finds_multiple_clusters() -> None:
    """DBSCAN should find at least two clusters on separated blobs."""
    matrix = _make_blobs(n_per_cluster=50, separation=10.0)

    result = fit_dbscan(matrix)

    assert result.n_clusters >= 2
    assert len(result.labels) == len(matrix)
