"""Model fitting for CP5 prediction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from xgboost import XGBRegressor

from ml.constants import RANDOM_STATE
from ml.prediction.constants import (
    FEATURE_COLUMNS,
    MODEL_LINEAR,
    MODEL_PERSISTENCE,
    MODEL_XGBOOST,
    TARGET_VARIABLE,
)


@dataclass(frozen=True)
class FitResult:
    """Fitted model outputs aligned with test rows."""

    modelo: str
    cultura_id: int
    feature_cols: tuple[str, ...]
    municipio_ids: np.ndarray
    anos: np.ndarray
    y_true: np.ndarray
    y_pred: np.ndarray
    estimator: Any | None = None


class PersistenceBaseline:
    """Naive baseline: predict y(t) = lag_1."""

    def fit(self, _x: pd.DataFrame, _y: pd.Series) -> PersistenceBaseline:
        return self

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return x["lag_1"].to_numpy(dtype=float)


def _prepare_supervised(
    df: pd.DataFrame,
    feature_cols: tuple[str, ...],
) -> pd.DataFrame:
    """Return rows with complete features and target."""
    return df.dropna(subset=[*feature_cols, TARGET_VARIABLE]).copy()


def fit_linear(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    cultura_id: int,
) -> FitResult:
    """Fit OLS linear regression on pooled train rows and predict on test."""
    feature_cols = FEATURE_COLUMNS
    train_complete = _prepare_supervised(train, feature_cols)
    test_complete = _prepare_supervised(test, feature_cols)

    if train_complete.empty or test_complete.empty:
        return _empty_result(MODEL_LINEAR, cultura_id, feature_cols)

    estimator = LinearRegression()
    x_train = train_complete.loc[:, feature_cols]
    y_train = train_complete[TARGET_VARIABLE]
    estimator.fit(x_train, y_train)

    x_test = test_complete.loc[:, feature_cols]
    y_pred = estimator.predict(x_test)

    return _build_result(
        modelo=MODEL_LINEAR,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        test_complete=test_complete,
        y_pred=y_pred,
        estimator=estimator,
    )


def fit_xgboost(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    cultura_id: int,
) -> FitResult:
    """Fit XGBoost regressor on pooled train rows and predict on test."""
    feature_cols = FEATURE_COLUMNS
    train_complete = _prepare_supervised(train, feature_cols)
    test_complete = _prepare_supervised(test, feature_cols)

    if train_complete.empty or test_complete.empty:
        return _empty_result(MODEL_XGBOOST, cultura_id, feature_cols)

    estimator = XGBRegressor(
        random_state=RANDOM_STATE,
        n_estimators=100,
        max_depth=6,
        learning_rate=0.1,
        n_jobs=-1,
    )
    x_train = train_complete.loc[:, feature_cols]
    y_train = train_complete[TARGET_VARIABLE]
    estimator.fit(x_train, y_train)

    x_test = test_complete.loc[:, feature_cols]
    y_pred = estimator.predict(x_test)

    return _build_result(
        modelo=MODEL_XGBOOST,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        test_complete=test_complete,
        y_pred=y_pred,
        estimator=estimator,
    )


def fit_persistence(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    cultura_id: int,
) -> FitResult:
    """Persistence baseline: y_hat(t) = lag_1; no training step."""
    _ = train
    feature_cols = ("lag_1",)
    test_complete = test.dropna(subset=["lag_1", TARGET_VARIABLE]).copy()

    if test_complete.empty:
        return _empty_result(MODEL_PERSISTENCE, cultura_id, feature_cols)

    estimator = PersistenceBaseline()
    y_pred = estimator.predict(test_complete.loc[:, ["lag_1"]])

    return _build_result(
        modelo=MODEL_PERSISTENCE,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        test_complete=test_complete,
        y_pred=y_pred,
        estimator=estimator,
    )


def _empty_result(
    modelo: str,
    cultura_id: int,
    feature_cols: tuple[str, ...],
) -> FitResult:
    return FitResult(
        modelo=modelo,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        municipio_ids=np.array([], dtype=int),
        anos=np.array([], dtype=int),
        y_true=np.array([], dtype=float),
        y_pred=np.array([], dtype=float),
        estimator=None,
    )


def _build_result(
    *,
    modelo: str,
    cultura_id: int,
    feature_cols: tuple[str, ...],
    test_complete: pd.DataFrame,
    y_pred: np.ndarray,
    estimator: Any | None,
) -> FitResult:
    return FitResult(
        modelo=modelo,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        municipio_ids=test_complete["municipio_id"].to_numpy(dtype=int),
        anos=test_complete["ano"].to_numpy(dtype=int),
        y_true=test_complete[TARGET_VARIABLE].to_numpy(dtype=float),
        y_pred=np.asarray(y_pred, dtype=float),
        estimator=estimator,
    )
