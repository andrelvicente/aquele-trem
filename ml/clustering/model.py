"""Clustering model fitting and hyperparameter selection."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
from sklearn.cluster import DBSCAN, KMeans

from ml.clustering.constants import (
    DBSCAN_EPS_GRID,
    DBSCAN_MAX_NOISE_FRACTION,
    DBSCAN_MIN_SAMPLES_GRID,
    K_MAX,
    K_MIN,
)
from ml.clustering.metrics import compute_silhouette
from ml.constants import RANDOM_STATE

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class KMeansSelection:
    """K-Means hyperparameter search result."""

    k: int
    inertia_curve: dict[int, float]
    silhouette_curve: dict[int, float]


@dataclass(frozen=True)
class KMeansResult:
    """Fitted K-Means model output."""

    labels: np.ndarray
    centroids_scaled: np.ndarray
    selection: KMeansSelection
    model: KMeans


@dataclass(frozen=True)
class DbscanSelection:
    """Best DBSCAN parameters from grid search."""

    eps: float
    min_samples: int
    noise_fraction: float


@dataclass(frozen=True)
class DbscanResult:
    """Fitted DBSCAN model output."""

    labels: np.ndarray
    selection: DbscanSelection
    n_clusters: int
    model: DBSCAN


def select_k_kmeans(feature_matrix: np.ndarray) -> KMeansSelection:
    """Select K by highest Silhouette in [K_MIN, K_MAX]; record inertia for elbow plot."""
    inertia_curve: dict[int, float] = {}
    silhouette_curve: dict[int, float] = {}

    best_k = K_MIN
    best_silhouette = float("-inf")

    for k in range(K_MIN, K_MAX + 1):
        model = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        labels = model.fit_predict(feature_matrix)
        inertia_curve[k] = float(model.inertia_)

        silhouette = compute_silhouette(feature_matrix, labels)
        if silhouette is not None:
            silhouette_curve[k] = silhouette
            if silhouette > best_silhouette:
                best_silhouette = silhouette
                best_k = k

    logger.info(
        "K-Means K selected: %d (best silhouette=%.4f)",
        best_k,
        best_silhouette if best_silhouette != float("-inf") else float("nan"),
    )
    return KMeansSelection(
        k=best_k,
        inertia_curve=inertia_curve,
        silhouette_curve=silhouette_curve,
    )


def fit_kmeans(feature_matrix: np.ndarray) -> KMeansResult:
    """Select K via Silhouette, fit K-Means, and return labels and scaled centroids."""
    selection = select_k_kmeans(feature_matrix)
    model = KMeans(n_clusters=selection.k, random_state=RANDOM_STATE, n_init=10)
    labels = model.fit_predict(feature_matrix)
    return KMeansResult(
        labels=labels,
        centroids_scaled=model.cluster_centers_,
        selection=selection,
        model=model,
    )


def _dbscan_noise_fraction(labels: np.ndarray) -> float:
    if len(labels) == 0:
        return 1.0
    return float(np.sum(labels < 0) / len(labels))


def select_dbscan_params(feature_matrix: np.ndarray) -> DbscanSelection:
    """Grid-search DBSCAN params; prefer highest Silhouette with acceptable noise."""
    best: DbscanSelection | None = None
    best_silhouette = float("-inf")

    for eps in DBSCAN_EPS_GRID:
        for min_samples in DBSCAN_MIN_SAMPLES_GRID:
            model = DBSCAN(eps=eps, min_samples=min_samples)
            labels = model.fit_predict(feature_matrix)
            noise_fraction = _dbscan_noise_fraction(labels)
            n_clusters = len(set(labels.tolist()) - {-1})

            if n_clusters < 2:
                continue
            if noise_fraction > DBSCAN_MAX_NOISE_FRACTION:
                continue

            silhouette = compute_silhouette(feature_matrix, labels, exclude_noise=True)
            if silhouette is None:
                continue

            if silhouette > best_silhouette:
                best_silhouette = silhouette
                best = DbscanSelection(
                    eps=eps,
                    min_samples=min_samples,
                    noise_fraction=noise_fraction,
                )

    if best is None:
        logger.warning(
            "DBSCAN grid search found no valid config; using defaults eps=0.5, min_samples=5",
        )
        return DbscanSelection(eps=0.5, min_samples=5, noise_fraction=1.0)

    logger.info(
        "DBSCAN selected: eps=%.2f, min_samples=%d (silhouette=%.4f, noise=%.1f%%)",
        best.eps,
        best.min_samples,
        best_silhouette,
        best.noise_fraction * 100,
    )
    return best


def fit_dbscan(feature_matrix: np.ndarray) -> DbscanResult:
    """Fit DBSCAN after grid search for eps and min_samples."""
    selection = select_dbscan_params(feature_matrix)
    model = DBSCAN(eps=selection.eps, min_samples=selection.min_samples)
    labels = model.fit_predict(feature_matrix)
    n_clusters = len(set(labels.tolist()) - {-1})
    return DbscanResult(
        labels=labels,
        selection=selection,
        n_clusters=n_clusters,
        model=model,
    )
