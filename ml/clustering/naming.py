"""Automatic cluster naming from centroid profiles."""

from __future__ import annotations

import numpy as np

from ml.clustering.constants import (
    CLUSTERING_FEATURE_COLUMNS,
    FEATURE_LABELS,
    LEVEL_LABELS,
)

# Features used to build short human-readable names (top distinguishing dimensions).
_NAMING_FEATURES: tuple[str, ...] = (
    "produtividade_media",
    "area_media",
    "cagr",
    "cv",
)


def _level_for_value(value: float, low: float, high: float) -> str:
    if value <= low:
        return "low"
    if value >= high:
        return "high"
    return "mid"


def _feature_phrase(feature: str, level: str) -> str:
    label = FEATURE_LABELS.get(feature, feature)
    prefix = LEVEL_LABELS.get(level, level)
    return f"{prefix} {label}"


def name_clusters(
    centroids_unscaled: np.ndarray,
    feature_names: tuple[str, ...] = CLUSTERING_FEATURE_COLUMNS,
) -> dict[int, str]:
    """Assign rule-based Portuguese names from unscaled centroid profiles."""
    if len(centroids_unscaled) == 0:
        return {}

    name_index = {name: idx for idx, name in enumerate(feature_names)}
    naming_indices = [name_index[f] for f in _NAMING_FEATURES if f in name_index]

    names: dict[int, str] = {}
    for cluster_id, centroid in enumerate(centroids_unscaled):
        deviations: list[tuple[float, str, str]] = []

        for feat_idx in naming_indices:
            feature = feature_names[feat_idx]
            values = centroids_unscaled[:, feat_idx]
            low = float(np.percentile(values, 33))
            high = float(np.percentile(values, 67))
            value = float(centroid[feat_idx])
            level = _level_for_value(value, low, high)
            mean_value = float(np.mean(values))
            deviation = abs(value - mean_value)
            deviations.append((deviation, feature, level))

        deviations.sort(key=lambda item: item[0], reverse=True)
        top = deviations[:2]
        if not top:
            names[cluster_id] = f"Perfil {cluster_id + 1}"
            continue

        phrases = [_feature_phrase(feature, level) for _, feature, level in top]
        names[cluster_id] = " / ".join(phrases)

    return names


def name_clusters_from_labels(
    unscaled_matrix: np.ndarray,
    labels: np.ndarray,
    feature_names: tuple[str, ...] = CLUSTERING_FEATURE_COLUMNS,
) -> dict[int, str]:
    """Name clusters from per-label centroids (e.g. DBSCAN); noise (-1) is ignored.

    Returns a mapping from the actual cluster label to its Portuguese name.
    """
    cluster_labels = sorted(int(label) for label in np.unique(labels) if label >= 0)
    if not cluster_labels:
        return {}

    centroids = np.vstack(
        [unscaled_matrix[labels == label].mean(axis=0) for label in cluster_labels]
    )
    positional = name_clusters(centroids, feature_names)
    return {label: positional[idx] for idx, label in enumerate(cluster_labels)}
