"""Temporal feature engineering for CP5 prediction."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.prediction.constants import (
    BUILT_FEATURE_COLUMNS,
    LAGS,
    PAM_SOURCE_COLUMNS,
    ROLLING_WINDOWS,
    TARGET_VARIABLE,
)

_REQUIRED_COLUMNS = (
    "municipio_id",
    "cultura_id",
    "ano",
    TARGET_VARIABLE,
    *PAM_SOURCE_COLUMNS,
)


def build_prediction_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build lag and rolling-mean features per municipality/crop time series.

    Features at year T use only production values from years strictly before T.
    Rows with any missing built feature or target are dropped.
    mun_baseline is injected after train/test split in loader.py.
    """
    missing = set(_REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        msg = f"Missing required columns: {sorted(missing)}"
        raise ValueError(msg)

    frame = df.loc[:, list(_REQUIRED_COLUMNS)].copy()
    frame = frame.sort_values(["municipio_id", "cultura_id", "ano"]).reset_index(drop=True)
    frame[TARGET_VARIABLE] = pd.to_numeric(frame[TARGET_VARIABLE], errors="coerce")

    for column in PAM_SOURCE_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    grouped = frame.groupby(["municipio_id", "cultura_id"], sort=False)

    # Forward-fill PAM columns within each series (past values only; ADR 005).
    for column in PAM_SOURCE_COLUMNS:
        frame[column] = grouped[column].transform(lambda series: series.ffill())

    production_grouped = grouped[TARGET_VARIABLE]
    for lag in LAGS:
        frame[f"lag_{lag}"] = production_grouped.shift(lag)

    for window in ROLLING_WINDOWS:
        frame[f"rolling_mean_{window}"] = production_grouped.transform(
            lambda series: series.shift(1).rolling(window=window, min_periods=window).mean()
        )

    for column in PAM_SOURCE_COLUMNS:
        frame[f"{column}_lag_1"] = grouped[column].shift(1)

    frame["delta_pct"] = frame["lag_1"] / frame["lag_2"] - 1.0
    frame["delta_pct"] = frame["delta_pct"].replace([np.inf, -np.inf], np.nan)

    complete = frame.dropna(subset=[*BUILT_FEATURE_COLUMNS, TARGET_VARIABLE])
    return complete.reset_index(drop=True)
