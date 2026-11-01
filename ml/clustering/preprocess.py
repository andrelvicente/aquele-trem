"""Feature matrix preprocessing for clustering."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from ml.clustering.constants import CLUSTERING_FEATURE_COLUMNS

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PreprocessedCrop:
    """Scaled feature matrix for one crop ready for clustering."""

    municipio_ids: np.ndarray
    feature_matrix: np.ndarray
    scaler: StandardScaler
    dropped_count: int


def prepare_crop_matrix(
    features_df: pd.DataFrame,
    cultura_id: int,
    feature_columns: tuple[str, ...] = CLUSTERING_FEATURE_COLUMNS,
) -> PreprocessedCrop | None:
    """Build a scaled feature matrix for one crop, dropping rows with null features."""
    crop_df = features_df.loc[features_df["cultura_id"] == cultura_id].copy()
    if crop_df.empty:
        return None

    total_rows = len(crop_df)
    complete_mask = crop_df[list(feature_columns)].notna().all(axis=1)
    complete_df = crop_df.loc[complete_mask].sort_values("municipio_id")
    dropped_count = total_rows - len(complete_df)

    if dropped_count:
        logger.info(
            "cultura_id=%d: dropped %d/%d municipalities with incomplete features",
            cultura_id,
            dropped_count,
            total_rows,
        )

    if complete_df.empty:
        logger.warning("cultura_id=%d: no municipalities with complete features", cultura_id)
        return None

    municipio_ids = complete_df["municipio_id"].to_numpy(dtype=int)
    raw_matrix = complete_df[list(feature_columns)].to_numpy(dtype=float)

    scaler = StandardScaler()
    scaled_matrix = scaler.fit_transform(raw_matrix)

    return PreprocessedCrop(
        municipio_ids=municipio_ids,
        feature_matrix=scaled_matrix,
        scaler=scaler,
        dropped_count=dropped_count,
    )
