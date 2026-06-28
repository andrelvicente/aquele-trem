"""Unit tests for CP5 evaluation metrics."""

from __future__ import annotations

import numpy as np
import pytest

from ml.prediction.metrics import compute_metrics, mae, mae_relative, r2, r2_within, rmse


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
    """compute_metrics must expose mae, rmse, r2, mae_relative and r2_within."""
    y_true = np.array([10.0, 20.0, 30.0])
    y_pred = np.array([12.0, 18.0, 33.0])
    municipio_ids = np.array([1, 1, 2])

    metrics = compute_metrics(y_true, y_pred, municipio_ids=municipio_ids)

    assert set(metrics) == {"mae", "rmse", "r2", "mae_relative", "r2_within"}
    assert all(np.isfinite(value) for value in metrics.values())


def test_mae_relative_scales_by_mean() -> None:
    """MAE relative should divide by mean of y_true."""
    y_true = np.array([100.0, 200.0, 300.0])
    y_pred = np.array([110.0, 190.0, 310.0])

    assert mae_relative(y_true, y_pred) == pytest.approx(mae(y_true, y_pred) / 200.0)


def test_r2_within_demeaned_by_municipality() -> None:
    """R² within should measure temporal fit after removing municipality means."""
    y_true = np.array([100.0, 110.0, 200.0, 210.0])
    y_pred = np.array([100.0, 110.0, 200.0, 210.0])
    municipio_ids = np.array([1, 1, 2, 2])

    assert r2_within(y_true, y_pred, municipio_ids) == pytest.approx(1.0)


def test_empty_arrays_return_nan_metrics() -> None:
    """Empty evaluation arrays should return NaN metrics."""
    metrics = compute_metrics(np.array([]), np.array([]))

    assert np.isnan(metrics["mae"])
    assert np.isnan(metrics["rmse"])
    assert np.isnan(metrics["r2"])
    assert np.isnan(metrics["mae_relative"])
    assert np.isnan(metrics["r2_within"])
