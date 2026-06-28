"""Prediction constants for CP5."""

from __future__ import annotations

from pathlib import Path
from typing import Final

# Target variable persisted in predicoes.variavel.
TARGET_VARIABLE: Final[str] = "quantidade_produzida"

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
MODEL_PERSISTENCE: Final[str] = "persistence"

MODELS: Final[tuple[str, ...]] = (MODEL_LINEAR, MODEL_XGBOOST, MODEL_PERSISTENCE)

# Feature columns fed to supervised models (persistence uses lag_1 only).
LAG_FEATURE_COLUMNS: Final[tuple[str, ...]] = tuple(f"lag_{lag}" for lag in LAGS)
ROLLING_FEATURE_COLUMNS: Final[tuple[str, ...]] = tuple(
    f"rolling_mean_{window}" for window in ROLLING_WINDOWS
)
FEATURE_COLUMNS: Final[tuple[str, ...]] = (
    *LAG_FEATURE_COLUMNS,
    *ROLLING_FEATURE_COLUMNS,
    "ano",
)

# Geographic scope: analytical focus on Minas Gerais.
TARGET_ESTADO: Final[str] = "MG"

# Report output directory (gitignored).
OUTPUT_DIR: Final[Path] = Path("data/processed/prediction")
