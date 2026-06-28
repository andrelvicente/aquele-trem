"""Train/test split and post-split feature injection for CP5."""

from __future__ import annotations

import pandas as pd

from ml.prediction.constants import (
    MUN_BASELINE_COLUMN,
    TARGET_VARIABLE,
    TEST_START_YEAR,
    TRAIN_CUTOFF_YEAR,
)


def split_train_test(feat_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split feature rows by temporal boundaries (no shuffle)."""
    train = feat_df[feat_df["ano"] <= TRAIN_CUTOFF_YEAR].copy()
    test = feat_df[feat_df["ano"] >= TEST_START_YEAR].copy()
    return train, test


def inject_mun_baseline(
    train: pd.DataFrame,
    test: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Add mun_baseline from train means and drop test rows without train history."""
    mun_means = train.groupby("municipio_id")[TARGET_VARIABLE].mean()
    train_out = train.copy()
    test_out = test.copy()
    train_out[MUN_BASELINE_COLUMN] = train_out["municipio_id"].map(mun_means)
    test_out[MUN_BASELINE_COLUMN] = test_out["municipio_id"].map(mun_means)
    test_out = test_out.dropna(subset=[MUN_BASELINE_COLUMN])
    return train_out, test_out, mun_means
