"""PCA and t-SNE visualizations for clustering results."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import plotly.express as px
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE

from ml.clustering.constants import TSNE_DEFAULT_PERPLEXITY, TSNE_MIN_SAMPLES
from ml.constants import RANDOM_STATE

logger = logging.getLogger(__name__)


def _build_scatter_df(
    coords: np.ndarray,
    labels: np.ndarray,
    municipio_ids: np.ndarray,
    cluster_names: dict[int, str] | None,
) -> dict[str, list[Any]]:
    label_series = labels.astype(int)
    display = []
    for label in label_series:
        if label < 0:
            display.append("Ruído")
        elif cluster_names and label in cluster_names:
            display.append(cluster_names[label])
        else:
            display.append(f"Cluster {label}")

    return {
        "x": coords[:, 0].tolist(),
        "y": coords[:, 1].tolist(),
        "cluster_id": label_series.tolist(),
        "cluster_label": display,
        "municipio_id": municipio_ids.tolist(),
    }


def _save_scatter(
    data: dict[str, list[Any]],
    *,
    title: str,
    output_path: Path,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig = px.scatter(
        data,
        x="x",
        y="y",
        color="cluster_label",
        hover_data=["municipio_id", "cluster_id"],
        title=title,
        labels={"x": "Componente 1", "y": "Componente 2", "cluster_label": "Cluster"},
    )
    fig.write_html(str(output_path), include_plotlyjs="cdn")


def save_pca_plot(
    feature_matrix: np.ndarray,
    labels: np.ndarray,
    municipio_ids: np.ndarray,
    *,
    cultura_slug: str,
    output_dir: Path,
    cluster_names: dict[int, str] | None = None,
    algoritmo: str = "kmeans",
) -> Path | None:
    """Project features with PCA(2) and save an interactive Plotly HTML scatter."""
    if len(feature_matrix) < 2:
        logger.warning("Skipping PCA for %s: fewer than 2 samples", cultura_slug)
        return None

    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(feature_matrix)
    data = _build_scatter_df(coords, labels, municipio_ids, cluster_names)
    output_path = output_dir / f"{cultura_slug}_{algoritmo}_pca.html"
    _save_scatter(
        data,
        title=f"PCA — {cultura_slug} ({algoritmo})",
        output_path=output_path,
    )
    return output_path


def save_tsne_plot(
    feature_matrix: np.ndarray,
    labels: np.ndarray,
    municipio_ids: np.ndarray,
    *,
    cultura_slug: str,
    output_dir: Path,
    cluster_names: dict[int, str] | None = None,
    algoritmo: str = "kmeans",
) -> Path | None:
    """Project features with t-SNE(2) and save an interactive Plotly HTML scatter."""
    n_samples = len(feature_matrix)
    if n_samples < TSNE_MIN_SAMPLES:
        logger.warning(
            "Skipping t-SNE for %s: %d samples (minimum %d)",
            cultura_slug,
            n_samples,
            TSNE_MIN_SAMPLES,
        )
        return None

    perplexity = min(TSNE_DEFAULT_PERPLEXITY, n_samples - 1)
    tsne = TSNE(
        n_components=2,
        random_state=RANDOM_STATE,
        perplexity=perplexity,
        init="pca",
        learning_rate="auto",
    )
    coords = tsne.fit_transform(feature_matrix)
    data = _build_scatter_df(coords, labels, municipio_ids, cluster_names)
    output_path = output_dir / f"{cultura_slug}_{algoritmo}_tsne.html"
    _save_scatter(
        data,
        title=f"t-SNE — {cultura_slug} ({algoritmo})",
        output_path=output_path,
    )
    return output_path
