"""Unit tests for CP5 evaluation metrics."""

from __future__ import annotations

import numpy as np
import pytest

from ml.prediction.metrics import compute_metrics, mae, r2, rmse


def test_perfect_predictions_zero_error() -> None:
    """Identical predictions should yield MAE=0, RMSE=0, R²=1."""
    y_true = np.array([1.0, 2.0, 3.0, 4.0])
    y_pred = np.array([1.0, 2.0, 3.0, 4.0])

    assert mae(y_true, y_pred) == pytest.approx(0.0)
    assert rmse(y_true, y_pred) == pytest.approx(0.0)
    assert r2(y_true, y_pred) == pytest.approx(1.0)


def test_known_mae_rmse_values() -> None:
    """Metrics on a simple synthetic pair should match hand-computed values."""
    y_true = np.array([3.0, 5.0, 7.0])
    y_pred = np.array([2.0, 6.0, 8.0])

    assert mae(y_true, y_pred) == pytest.approx(1.0)
    assert rmse(y_true, y_pred) == pytest.approx(1.0)


def test_compute_metrics_returns_all_keys() -> None:
    """compute_metrics must expose mae, rmse and r2."""
    y_true = np.array([10.0, 20.0, 30.0])
    y_pred = np.array([12.0, 18.0, 33.0])

    metrics = compute_metrics(y_true, y_pred)

    assert set(metrics) == {"mae", "rmse", "r2"}
    assert all(np.isfinite(value) for value in metrics.values())


def test_empty_arrays_return_nan_metrics() -> None:
    """Empty evaluation arrays should return NaN metrics."""
    metrics = compute_metrics(np.array([]), np.array([]))

    assert np.isnan(metrics["mae"])
    assert np.isnan(metrics["rmse"])
    assert np.isnan(metrics["r2"])
