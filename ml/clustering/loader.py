"""Load features, run clustering, and persist results."""

from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from db.constants import LOADER_CHUNK_SIZE
from db.models import Cluster, Cultura, FeaturesMl, Municipio
from ml.artifacts import write_estimator
from ml.clustering.constants import (
    ALGO_DBSCAN,
    ALGO_KMEANS,
    CLUSTERING_FEATURE_COLUMNS,
    COVERAGE_WARNING_THRESHOLD,
    OUTPUT_DIR,
    PCA_MULTICOLLINEARITY_PC1_THRESHOLD,
    RELATIVE_FEATURE_COLUMNS,
    SILHOUETTE_PLATEAU_FACTOR,
    TARGET_ESTADO,
)
from ml.clustering.metrics import (
    compute_calinski_harabasz,
    compute_davies_bouldin,
    compute_silhouette,
)
from ml.clustering.model import fit_dbscan, fit_kmeans
from ml.clustering.naming import name_clusters, name_clusters_from_labels
from ml.clustering.preprocess import prepare_crop_matrix
from ml.clustering.visualize import save_pca_plot, save_tsne_plot
from ml.constants import RANDOM_STATE

logger = logging.getLogger(__name__)

NOISE_CLUSTER_NAME = "Ruído"

_FEATURE_COLUMNS_DB = (
    "municipio_id",
    "cultura_id",
    *CLUSTERING_FEATURE_COLUMNS,
)


def _chunked(records: list[dict[str, object]], size: int) -> list[list[dict[str, object]]]:
    return [records[index : index + size] for index in range(0, len(records), size)]


def read_features(session: Session, *, estado: str = TARGET_ESTADO) -> pd.DataFrame:
    """Read ML features for municipalities in the target state."""
    rows = session.execute(
        select(
            FeaturesMl.municipio_id,
            FeaturesMl.cultura_id,
            FeaturesMl.produtividade_media,
            FeaturesMl.cagr,
            FeaturesMl.volatilidade,
            FeaturesMl.cv,
            FeaturesMl.area_media,
            FeaturesMl.valor_medio,
            Cultura.slug.label("cultura_slug"),
            Cultura.nome_display.label("cultura_nome"),
        )
        .join(Municipio, FeaturesMl.municipio_id == Municipio.id)
        .join(Cultura, FeaturesMl.cultura_id == Cultura.id)
        .where(Municipio.estado == estado)
        .order_by(FeaturesMl.cultura_id, FeaturesMl.municipio_id)
    ).all()
    return pd.DataFrame(rows, columns=[*_FEATURE_COLUMNS_DB, "cultura_slug", "cultura_nome"])


def _build_cluster_records(
    municipio_ids: list[int],
    cultura_id: int,
    labels: list[int],
    algoritmo: str,
    run_id: uuid.UUID,
    cluster_names: dict[int, str] | None,
) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for municipio_id, label in zip(municipio_ids, labels, strict=True):
        cluster_nome = None
        if label < 0:
            cluster_nome = NOISE_CLUSTER_NAME
        elif cluster_names is not None:
            cluster_nome = cluster_names.get(int(label))
        records.append(
            {
                "municipio_id": int(municipio_id),
                "cultura_id": int(cultura_id),
                "algoritmo": algoritmo,
                "cluster_id": int(label),
                "cluster_nome": cluster_nome,
                "run_id": run_id,
            }
        )
    return records


def upsert_clusters(
    session: Session,
    records: list[dict[str, object]],
    chunk_size: int = LOADER_CHUNK_SIZE,
) -> int:
    """Upsert cluster assignments idempotently. Returns number of rows attempted."""
    attempted = 0
    for chunk in _chunked(records, chunk_size):
        stmt = insert(Cluster).values(chunk)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_clusters_municipio_cultura_algoritmo_run",
            set_={
                "cluster_id": stmt.excluded.cluster_id,
                "cluster_nome": stmt.excluded.cluster_nome,
            },
        )
        session.execute(stmt)
        attempted += len(chunk)

    session.flush()
    return attempted


def _serialize_curves(curve: dict[int, float]) -> dict[str, float]:
    return {str(k): float(v) for k, v in curve.items()}


def _compute_pca_variance_explained(feature_matrix: np.ndarray) -> list[float]:
    """Return explained variance ratio for the first two principal components."""
    if len(feature_matrix) < 2:
        return [0.0, 0.0]
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    pca.fit(feature_matrix)
    return [float(value) for value in pca.explained_variance_ratio_]


def _silhouette_plateau(silhouette_curve: dict[int, float]) -> list[int]:
    """Return k values within SILHOUETTE_PLATEAU_FACTOR of the maximum Silhouette."""
    if not silhouette_curve:
        return []
    max_silhouette = max(silhouette_curve.values())
    threshold = max_silhouette * SILHOUETTE_PLATEAU_FACTOR
    return sorted(k for k, score in silhouette_curve.items() if score >= threshold)


def _coverage_warning(municipios_used: int, municipios_dropped: int) -> bool:
    total = municipios_used + municipios_dropped
    if total == 0:
        return False
    return (municipios_dropped / total) > COVERAGE_WARNING_THRESHOLD


def _cluster_crop(
    features_df: pd.DataFrame,
    cultura_id: int,
    cultura_slug: str,
    run_id: uuid.UUID,
    output_dir: Path,
    feature_columns: tuple[str, ...],
) -> tuple[list[dict[str, object]], dict[str, Any], dict[str, Any]]:
    """Run K-Means and DBSCAN for one crop; return DB records and report section."""
    preprocessed = prepare_crop_matrix(
        features_df,
        cultura_id,
        feature_columns=feature_columns,
    )
    if preprocessed is None:
        return [], {"skipped": True, "reason": "no complete feature rows"}, {}

    km = fit_kmeans(preprocessed.feature_matrix)
    centroids_unscaled = preprocessed.scaler.inverse_transform(km.centroids_scaled)
    cluster_names = name_clusters(centroids_unscaled, feature_names=feature_columns)

    km_silhouette = compute_silhouette(preprocessed.feature_matrix, km.labels)
    km_davies_bouldin = compute_davies_bouldin(preprocessed.feature_matrix, km.labels)
    km_calinski_harabasz = compute_calinski_harabasz(preprocessed.feature_matrix, km.labels)

    pca_variance = _compute_pca_variance_explained(preprocessed.feature_matrix)
    multicollinearity_warning = (
        len(pca_variance) > 0 and pca_variance[0] > PCA_MULTICOLLINEARITY_PC1_THRESHOLD
    )
    silhouette_plateau = _silhouette_plateau(km.selection.silhouette_curve)

    save_pca_plot(
        preprocessed.feature_matrix,
        km.labels,
        preprocessed.municipio_ids,
        cultura_slug=cultura_slug,
        output_dir=output_dir,
        cluster_names=cluster_names,
        algoritmo=ALGO_KMEANS,
    )
    save_tsne_plot(
        preprocessed.feature_matrix,
        km.labels,
        preprocessed.municipio_ids,
        cultura_slug=cultura_slug,
        output_dir=output_dir,
        cluster_names=cluster_names,
        algoritmo=ALGO_KMEANS,
    )

    db = fit_dbscan(preprocessed.feature_matrix)
    db_silhouette = compute_silhouette(
        preprocessed.feature_matrix,
        db.labels,
        exclude_noise=True,
    )
    db_davies_bouldin = compute_davies_bouldin(
        preprocessed.feature_matrix,
        db.labels,
        exclude_noise=True,
    )
    db_calinski_harabasz = compute_calinski_harabasz(
        preprocessed.feature_matrix,
        db.labels,
        exclude_noise=True,
    )

    db_cluster_names = name_clusters_from_labels(
        preprocessed.scaler.inverse_transform(preprocessed.feature_matrix),
        db.labels,
        feature_names=feature_columns,
    )

    save_pca_plot(
        preprocessed.feature_matrix,
        db.labels,
        preprocessed.municipio_ids,
        cultura_slug=cultura_slug,
        output_dir=output_dir,
        cluster_names=db_cluster_names,
        algoritmo=ALGO_DBSCAN,
    )
    save_tsne_plot(
        preprocessed.feature_matrix,
        db.labels,
        preprocessed.municipio_ids,
        cultura_slug=cultura_slug,
        output_dir=output_dir,
        cluster_names=db_cluster_names,
        algoritmo=ALGO_DBSCAN,
    )

    municipio_ids = preprocessed.municipio_ids.tolist()
    municipios_used = len(municipio_ids)
    municipios_dropped = preprocessed.dropped_count
    records = _build_cluster_records(
        municipio_ids,
        cultura_id,
        km.labels.tolist(),
        ALGO_KMEANS,
        run_id,
        cluster_names,
    )
    records.extend(
        _build_cluster_records(
            municipio_ids,
            cultura_id,
            db.labels.tolist(),
            ALGO_DBSCAN,
            run_id,
            db_cluster_names,
        )
    )

    report_section: dict[str, Any] = {
        "cultura_id": cultura_id,
        "cultura_slug": cultura_slug,
        "municipios_used": municipios_used,
        "municipios_dropped": municipios_dropped,
        "coverage_warning": _coverage_warning(municipios_used, municipios_dropped),
        "pca_variance_explained": pca_variance,
        "multicollinearity_warning": multicollinearity_warning,
        "kmeans": {
            "k_selected": km.selection.k,
            "inertia_curve": _serialize_curves(km.selection.inertia_curve),
            "silhouette_curve": _serialize_curves(km.selection.silhouette_curve),
            "silhouette_plateau": silhouette_plateau,
            "silhouette": km_silhouette,
            "davies_bouldin": km_davies_bouldin,
            "calinski_harabasz": km_calinski_harabasz,
            "cluster_names": {str(k): v for k, v in cluster_names.items()},
            "sizes": {
                str(label): int(np.sum(km.labels == label))
                for label in sorted(set(km.labels.tolist()))
            },
            "centroids_unscaled": centroids_unscaled.tolist(),
            "assignments": [
                {"municipio_id": int(municipio_id), "cluster_id": int(label)}
                for municipio_id, label in zip(municipio_ids, km.labels.tolist(), strict=True)
            ],
        },
        "dbscan": {
            "eps": db.selection.eps,
            "min_samples": db.selection.min_samples,
            "noise_fraction": db.selection.noise_fraction,
            "n_clusters": db.n_clusters,
            "cluster_names": {str(k): v for k, v in db_cluster_names.items()},
            "silhouette": db_silhouette,
            "davies_bouldin": db_davies_bouldin,
            "calinski_harabasz": db_calinski_harabasz,
        },
    }
    return (
        records,
        report_section,
        {
            "scaler": preprocessed.scaler,
            "kmeans": km.model,
            "dbscan": db.model,
        },
    )


def _write_report(report: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report_path


def run_clustering(
    session: Session,
    *,
    output_dir: Path = OUTPUT_DIR,
    estado: str = TARGET_ESTADO,
    feature_columns: tuple[str, ...] = CLUSTERING_FEATURE_COLUMNS,
    persist: bool = True,
) -> dict[str, Any]:
    """Run clustering for every crop in the target state and persist to clusters."""
    unknown = [name for name in feature_columns if name not in CLUSTERING_FEATURE_COLUMNS]
    if unknown:
        msg = f"Unknown clustering features: {unknown}"
        raise ValueError(msg)
    allowed = (CLUSTERING_FEATURE_COLUMNS, RELATIVE_FEATURE_COLUMNS)
    if feature_columns not in allowed:
        msg = "feature_columns must be the full set or the relative subset"
        raise ValueError(msg)

    features_df = read_features(session, estado=estado)
    if features_df.empty:
        msg = f"No features found for estado={estado} — run ml.features first"
        raise ValueError(msg)

    run_id = uuid.uuid4()
    all_records: list[dict[str, object]] = []
    culturas_report: dict[str, Any] = {}
    estimators: dict[str, Any] = {}

    for cultura_id in sorted(features_df["cultura_id"].unique()):
        slug_row = features_df.loc[features_df["cultura_id"] == cultura_id, "cultura_slug"]
        cultura_slug = str(slug_row.iloc[0])
        logger.info("Clustering cultura=%s (id=%d)", cultura_slug, cultura_id)

        records, section, bundle = _cluster_crop(
            features_df,
            int(cultura_id),
            cultura_slug,
            run_id,
            output_dir,
            feature_columns,
        )
        all_records.extend(records)
        culturas_report[cultura_slug] = section
        if bundle:
            estimators[cultura_slug] = bundle

    if persist and all_records:
        upserted = upsert_clusters(session, all_records)
        logger.info("Persisted %d cluster rows (run_id=%s)", upserted, run_id)
    else:
        upserted = 0
        if not persist:
            logger.info("Skipped cluster upsert (persist=False, run_id=%s)", run_id)
        else:
            logger.warning("No cluster rows to persist")

    report: dict[str, Any] = {
        "run_id": str(run_id),
        "estado": estado,
        "feature_columns": list(feature_columns),
        "persisted": persist,
        "rows_persisted": upserted,
        "estimator_sha256": write_estimator(
            {"run_id": str(run_id), "culturas": estimators},
            output_dir,
        ),
        "culturas": culturas_report,
    }
    report_path = _write_report(report, output_dir)
    report["report_path"] = str(report_path)
    return report
