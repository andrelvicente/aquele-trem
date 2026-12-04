"""Prediction constants for CP5."""

from __future__ import annotations

from pathlib import Path
from typing import Final

# Target variable persisted in predicoes.variavel.
TARGET_VARIABLE: Final[str] = "quantidade_produzida"

# PAM source columns for exogenous lag features (v3).
PAM_SOURCE_COLUMNS: Final[tuple[str, ...]] = (
    "area_plantada",
    "area_colhida",
    "rendimento_medio",
)

# Lag order for autoregressive features.
LAGS: Final[tuple[int, ...]] = (1, 2, 3)

# Rolling window sizes (computed on shifted series: t-1 .. t-window).
ROLLING_WINDOWS: Final[tuple[int, ...]] = (3, 5)

# Temporal split boundaries (never shuffle time-series data).
TRAIN_CUTOFF_YEAR: Final[int] = 2019
TEST_START_YEAR: Final[int] = 2020

# Model identifiers persisted in predicoes.modelo.
MODEL_LINEAR: Final[str] = "linear_regression"
MODEL_XGBOOST: Final[str] = "xgboost"
MODEL_RIDGE: Final[str] = "ridge"
MODEL_PERSISTENCE: Final[str] = "persistence"
MODEL_LINEAR_WITHIN: Final[str] = "linear_within"

MODELS: Final[tuple[str, ...]] = (
    MODEL_LINEAR,
    MODEL_XGBOOST,
    MODEL_RIDGE,
    MODEL_PERSISTENCE,
    MODEL_LINEAR_WITHIN,
)

# XGBoost hyperparameter search (internal validation split, no test leakage).
XGBOOST_VAL_CUTOFF_YEAR: Final[int] = 2017
XGBOOST_MAX_DEPTH_GRID: Final[tuple[int, ...]] = (2, 3, 4, 5)
XGBOOST_EARLY_STOPPING_ROUNDS: Final[int] = 10
XGBOOST_N_ESTIMATORS: Final[int] = 100
XGBOOST_LEARNING_RATE: Final[float] = 0.1

# Ridge regularization grid (RidgeCV with a year-expanding split).
RIDGE_ALPHAS: Final[tuple[float, ...]] = (0.1, 1.0, 10.0, 100.0)
RIDGE_CV_SPLITS: Final[int] = 3

# Feature columns fed to supervised models (persistence uses lag_1 only).
LAG_FEATURE_COLUMNS: Final[tuple[str, ...]] = tuple(f"lag_{lag}" for lag in LAGS)
ROLLING_FEATURE_COLUMNS: Final[tuple[str, ...]] = tuple(
    f"rolling_mean_{window}" for window in ROLLING_WINDOWS
)
PAM_LAG_FEATURE_COLUMNS: Final[tuple[str, ...]] = tuple(
    f"{column}_lag_1" for column in PAM_SOURCE_COLUMNS
)
MUN_BASELINE_COLUMN: Final[str] = "mun_baseline"

# Built in features.py (mun_baseline is injected post-split in loader.py).
BUILT_FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    *LAG_FEATURE_COLUMNS,
    *ROLLING_FEATURE_COLUMNS,
    "ano",
    "delta_pct",
    *PAM_LAG_FEATURE_COLUMNS,
)

FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    *BUILT_FEATURE_COLUMNS,
    MUN_BASELINE_COLUMN,
)

# Geographic scope: analytical focus on Minas Gerais.
TARGET_ESTADO: Final[str] = "MG"

# Report output directory (gitignored).
OUTPUT_DIR: Final[Path] = Path("data/processed/prediction")
