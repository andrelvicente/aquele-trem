"""Unit tests for clustering metrics."""

from __future__ import annotations

import numpy as np
import pytest

from ml.clustering.metrics import (
    compute_calinski_harabasz,
    compute_davies_bouldin,
    compute_silhouette,
)


def test_silhouette_well_separated_clusters() -> None:
    """Separated blobs should yield a positive Silhouette score."""
    rng = np.random.default_rng(42)
    cluster_a = rng.normal(loc=0.0, scale=0.1, size=(30, 2))
    cluster_b = rng.normal(loc=5.0, scale=0.1, size=(30, 2))
    matrix = np.vstack([cluster_a, cluster_b])
    labels = np.array([0] * 30 + [1] * 30)

    score = compute_silhouette(matrix, labels)

    assert score is not None
    assert score > 0.5


def test_silhouette_single_cluster_returns_none() -> None:
    """Silhouette is undefined with only one cluster."""
    matrix = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]])
    labels = np.array([0, 0, 0])

    assert compute_silhouette(matrix, labels) is None


def test_silhouette_exclude_noise() -> None:
    """exclude_noise should ignore DBSCAN noise points."""
    matrix = np.array(
        [
            [0.0, 0.0],
            [0.1, 0.0],
            [5.0, 5.0],
            [5.1, 5.0],
            [100.0, 100.0],
        ]
    )
    labels = np.array([0, 0, 1, 1, -1])

    score = compute_silhouette(matrix, labels, exclude_noise=True)

    assert score is not None
    assert score > 0


def test_davies_bouldin_requires_two_clusters() -> None:
    """Davies-Bouldin is undefined with fewer than two clusters."""
    matrix = np.array([[0.0, 0.0], [1.0, 1.0]])
    labels = np.array([0, 0])

    assert compute_davies_bouldin(matrix, labels) is None


def test_davies_bouldin_well_separated() -> None:
    """Well-separated clusters should have a low Davies-Bouldin index."""
    matrix = np.array(
        [
            [0.0, 0.0],
            [0.1, 0.0],
            [5.0, 5.0],
            [5.1, 5.0],
        ]
    )
    labels = np.array([0, 0, 1, 1])

    score = compute_davies_bouldin(matrix, labels)

    assert score is not None
    assert score == pytest.approx(0.0, abs=0.5)


def test_calinski_harabasz_well_separated() -> None:
    """Well-separated clusters should yield a high Calinski-Harabasz score."""
    matrix = np.array(
        [
            [0.0, 0.0],
            [0.1, 0.0],
            [5.0, 5.0],
            [5.1, 5.0],
        ]
    )
    labels = np.array([0, 0, 1, 1])

    score = compute_calinski_harabasz(matrix, labels)

    assert score is not None
    assert score > 10.0


def test_calinski_harabasz_single_cluster_returns_none() -> None:
    """Calinski-Harabasz is undefined with only one cluster."""
    matrix = np.array([[0.0, 0.0], [1.0, 1.0]])
    labels = np.array([0, 0])

    assert compute_calinski_harabasz(matrix, labels) is None
