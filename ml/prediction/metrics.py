"""Evaluation metrics for CP5 prediction models."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean Absolute Error."""
    return float(mean_absolute_error(y_true, y_pred))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Root Mean Squared Error."""
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Coefficient of determination (R²)."""
    return float(r2_score(y_true, y_pred))


def mae_relative(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """MAE divided by mean of y_true — scale-free error for cross-crop comparison."""
    if len(y_true) == 0:
        return float("nan")
    mean_true = float(np.mean(y_true))
    if mean_true == 0.0:
        return float("nan")
    return mae(y_true, y_pred) / mean_true


def r2_within(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    municipio_ids: np.ndarray,
) -> float:
    """R² after demeaning y_true and y_pred by municipality mean (within-panel variance)."""
    if len(y_true) == 0:
        return float("nan")

    unique_ids = np.unique(municipio_ids)
    y_true_demeaned = np.empty_like(y_true, dtype=float)
    y_pred_demeaned = np.empty_like(y_pred, dtype=float)

    for municipio_id in unique_ids:
        mask = municipio_ids == municipio_id
        y_true_demeaned[mask] = y_true[mask] - np.mean(y_true[mask])
        y_pred_demeaned[mask] = y_pred[mask] - np.mean(y_pred[mask])

    return float(r2_score(y_true_demeaned, y_pred_demeaned))


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    *,
    municipio_ids: np.ndarray | None = None,
) -> dict[str, float]:
    """Return MAE, RMSE, R², MAE relative and optionally R² within for one evaluation."""
    if len(y_true) == 0:
        return {
            "mae": float("nan"),
            "rmse": float("nan"),
            "r2": float("nan"),
            "mae_relative": float("nan"),
            "r2_within": float("nan"),
        }

    metrics: dict[str, float] = {
        "mae": mae(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "r2": r2(y_true, y_pred),
        "mae_relative": mae_relative(y_true, y_pred),
    }

    if municipio_ids is not None and len(municipio_ids) == len(y_true):
        metrics["r2_within"] = r2_within(y_true, y_pred, municipio_ids)
    else:
        metrics["r2_within"] = float("nan")

    return metrics
