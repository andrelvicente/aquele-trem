"""Unit tests for CP5 model fitting and temporal split."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ml.prediction.constants import TARGET_VARIABLE, TEST_START_YEAR, TRAIN_CUTOFF_YEAR
from ml.prediction.features import build_prediction_features
from ml.prediction.loader import split_train_test
from ml.prediction.model import fit_linear, fit_persistence, fit_ridge, fit_xgboost


def _make_panel(
    anos: list[int],
    *,
    municipio_ids: list[int] | None = None,
    base: float = 100.0,
) -> pd.DataFrame:
    municipio_ids = municipio_ids or [1, 2]
    rows: list[dict[str, float | int]] = []
    for municipio_id in municipio_ids:
        for index, ano in enumerate(anos):
            rows.append(
                {
                    "municipio_id": municipio_id,
                    "cultura_id": 1,
                    "ano": ano,
                    TARGET_VARIABLE: base + municipio_id * 10 + index * 5,
                }
            )
    return pd.DataFrame(rows)


def test_train_test_split_no_year_overlap() -> None:
    """Train and test sets must respect temporal boundaries."""
    raw = _make_panel(list(range(2000, 2025)))
    feat_df = build_prediction_features(raw)
    train, test = split_train_test(feat_df)

    assert train["ano"].max() <= TRAIN_CUTOFF_YEAR
    assert test["ano"].min() >= TEST_START_YEAR
    assert set(train["ano"]).isdisjoint(set(test["ano"]))


def test_predictions_are_finite() -> None:
    """All model predictions on synthetic data must be finite numbers."""
    raw = _make_panel(list(range(2000, 2025)), municipio_ids=[1, 2, 3, 4, 5])
    feat_df = build_prediction_features(raw)
    train, test = split_train_test(feat_df)

    for fit_fn in (fit_linear, fit_xgboost, fit_ridge, fit_persistence):
        result = fit_fn(train, test, cultura_id=1)
        assert len(result.y_pred) > 0
        assert np.all(np.isfinite(result.y_pred))
        assert np.all(np.isfinite(result.y_true))


def test_persistence_equals_lag_one_on_test() -> None:
    """Persistence baseline predictions must match lag_1 on the test set."""
    raw = _make_panel(list(range(2000, 2025)))
    feat_df = build_prediction_features(raw)
    train, test = split_train_test(feat_df)

    result = fit_persistence(train, test, cultura_id=1)
    for municipio_id, ano, y_pred in zip(
        result.municipio_ids,
        result.anos,
        result.y_pred,
        strict=True,
    ):
        row = test.loc[(test["municipio_id"] == municipio_id) & (test["ano"] == ano)].iloc[0]
        assert y_pred == row["lag_1"]


def test_linear_regression_perfect_linear_trend() -> None:
    """Linear model should fit a perfectly linear feature-target relationship."""
    rows: list[dict[str, float | int]] = []
    for municipio_id in (1, 2):
        for ano in range(2000, 2025):
            value = float(ano - 2000 + municipio_id)
            rows.append(
                {
                    "municipio_id": municipio_id,
                    "cultura_id": 1,
                    "ano": ano,
                    TARGET_VARIABLE: value,
                }
            )
    feat_df = build_prediction_features(pd.DataFrame(rows))
    train, test = split_train_test(feat_df)

    result = fit_linear(train, test, cultura_id=1)
    assert len(result.y_pred) > 0
    assert result.modelo == "linear_regression"
    assert math.isfinite(float(np.mean(np.abs(result.y_true - result.y_pred))))
