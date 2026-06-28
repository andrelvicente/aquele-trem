"""Clustering evaluation metrics."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)


def compute_silhouette(
    feature_matrix: np.ndarray,
    labels: np.ndarray,
    *,
    exclude_noise: bool = False,
) -> float | None:
    """Return mean Silhouette score, or None when undefined."""
    labels = np.asarray(labels)
    if exclude_noise:
        mask = labels >= 0
        if not mask.any():
            return None
        feature_matrix = feature_matrix[mask]
        labels = labels[mask]

    unique_labels = np.unique(labels)
    if len(unique_labels) < 2:
        return None
    if len(feature_matrix) <= len(unique_labels):
        return None

    return float(silhouette_score(feature_matrix, labels))


def compute_davies_bouldin(
    feature_matrix: np.ndarray,
    labels: np.ndarray,
    *,
    exclude_noise: bool = False,
) -> float | None:
    """Return Davies-Bouldin index (lower is better), or None when undefined."""
    labels = np.asarray(labels)
    if exclude_noise:
        mask = labels >= 0
        if not mask.any():
            return None
        feature_matrix = feature_matrix[mask]
        labels = labels[mask]

    unique_labels = np.unique(labels)
    if len(unique_labels) < 2:
        return None

    return float(davies_bouldin_score(feature_matrix, labels))


def compute_calinski_harabasz(
    feature_matrix: np.ndarray,
    labels: np.ndarray,
    *,
    exclude_noise: bool = False,
) -> float | None:
    """Return Calinski-Harabasz index (higher is better), or None when undefined."""
    labels = np.asarray(labels)
    if exclude_noise:
        mask = labels >= 0
        if not mask.any():
            return None
        feature_matrix = feature_matrix[mask]
        labels = labels[mask]

    unique_labels = np.unique(labels)
    if len(unique_labels) < 2:
        return None
    if len(feature_matrix) <= len(unique_labels):
        return None

    return float(calinski_harabasz_score(feature_matrix, labels))
