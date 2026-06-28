"""Temporal feature engineering for CP5 prediction."""

from __future__ import annotations

import pandas as pd

from ml.prediction.constants import FEATURE_COLUMNS, LAGS, ROLLING_WINDOWS, TARGET_VARIABLE

_REQUIRED_COLUMNS = ("municipio_id", "cultura_id", "ano", TARGET_VARIABLE)


def build_prediction_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build lag and rolling-mean features per municipality/crop time series.

    Features at year T use only production values from years strictly before T.
    Rows with any missing feature or target are dropped.
    """
    missing = set(_REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        msg = f"Missing required columns: {sorted(missing)}"
        raise ValueError(msg)

    frame = df.loc[:, list(_REQUIRED_COLUMNS)].copy()
    frame = frame.sort_values(["municipio_id", "cultura_id", "ano"]).reset_index(drop=True)
    frame[TARGET_VARIABLE] = pd.to_numeric(frame[TARGET_VARIABLE], errors="coerce")

    grouped = frame.groupby(["municipio_id", "cultura_id"], sort=False)[TARGET_VARIABLE]

    for lag in LAGS:
        frame[f"lag_{lag}"] = grouped.shift(lag)

    for window in ROLLING_WINDOWS:
        frame[f"rolling_mean_{window}"] = grouped.transform(
            lambda series: series.shift(1).rolling(window=window, min_periods=window).mean()
        )

    feature_cols = list(FEATURE_COLUMNS)
    complete = frame.dropna(subset=[*feature_cols, TARGET_VARIABLE])
    return complete.reset_index(drop=True)
