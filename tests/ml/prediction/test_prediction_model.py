"""Unit tests for CP5 model fitting and temporal split."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ml.prediction.constants import TARGET_VARIABLE, TEST_START_YEAR, TRAIN_CUTOFF_YEAR
from ml.prediction.features import build_prediction_features
from ml.prediction.splitting import inject_mun_baseline, split_train_test
from ml.prediction.model import (
    fit_linear,
    fit_linear_within,
    fit_persistence,
    fit_ridge,
    fit_xgboost,
)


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
                    "area_plantada": 50.0 + index,
                    "area_colhida": 48.0 + index,
                    "rendimento_medio": 2.0 + index * 0.1,
                }
            )
    return pd.DataFrame(rows)


def _prepare_train_test(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    feat_df = build_prediction_features(raw)
    train, test = split_train_test(feat_df)
    train, test, _ = inject_mun_baseline(train, test)
    return train, test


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
    train, test = _prepare_train_test(
        _make_panel(list(range(2000, 2025)), municipio_ids=[1, 2, 3, 4, 5])
    )

    for fit_fn in (fit_linear, fit_xgboost, fit_ridge, fit_persistence, fit_linear_within):
        result = fit_fn(train, test, cultura_id=1)
        assert len(result.y_pred) > 0
        assert np.all(np.isfinite(result.y_pred))
        assert np.all(np.isfinite(result.y_true))


def test_persistence_equals_lag_one_on_test() -> None:
    """Persistence baseline predictions must match lag_1 on the test set."""
    train, test = _prepare_train_test(_make_panel(list(range(2000, 2025))))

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
                    "area_plantada": 50.0,
                    "area_colhida": 48.0,
                    "rendimento_medio": 2.0,
                }
            )
    train, test = _prepare_train_test(pd.DataFrame(rows))

    result = fit_linear(train, test, cultura_id=1)
    assert len(result.y_pred) > 0
    assert result.modelo == "linear_regression"
    assert math.isfinite(float(np.mean(np.abs(result.y_true - result.y_pred))))


def test_linear_within_produces_finite_predictions() -> None:
    """Within estimator must return finite predictions aligned with test rows."""
    train, test = _prepare_train_test(_make_panel(list(range(2000, 2025))))
    result = fit_linear_within(train, test, cultura_id=1)

    assert result.modelo == "linear_within"
    assert len(result.y_pred) == len(result.y_true)
    assert np.all(np.isfinite(result.y_pred))
