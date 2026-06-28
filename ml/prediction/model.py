"""Model fitting for CP5 prediction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor

from ml.constants import RANDOM_STATE
from ml.prediction.constants import (
    FEATURE_COLUMNS,
    MODEL_LINEAR,
    MODEL_LINEAR_WITHIN,
    MODEL_PERSISTENCE,
    MODEL_RIDGE,
    MODEL_XGBOOST,
    RIDGE_ALPHAS,
    RIDGE_CV_SPLITS,
    TARGET_VARIABLE,
    XGBOOST_EARLY_STOPPING_ROUNDS,
    XGBOOST_LEARNING_RATE,
    XGBOOST_MAX_DEPTH_GRID,
    XGBOOST_N_ESTIMATORS,
    XGBOOST_VAL_CUTOFF_YEAR,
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
    feature_importances: dict[str, float] | None = None
    hyperparams: dict[str, Any] | None = None


class PersistenceBaseline:
    """Naive baseline: predict y(t) = lag_1."""

    def fit(self, _x: pd.DataFrame, _y: pd.Series) -> PersistenceBaseline:
        return self

    def predict(self, x: pd.DataFrame) -> np.ndarray:
        return cast(np.ndarray, x["lag_1"].to_numpy(dtype=float))


def _prepare_supervised(
    df: pd.DataFrame,
    feature_cols: tuple[str, ...],
) -> pd.DataFrame:
    """Return rows with complete features and target."""
    return df.dropna(subset=[*feature_cols, TARGET_VARIABLE]).copy()


def _normalize_importances(values: np.ndarray) -> dict[str, float]:
    """Normalize absolute values to sum to 1.0 for comparable feature weights."""
    abs_values = np.abs(values.astype(float))
    total = float(abs_values.sum())
    if total == 0.0:
        return {name: 0.0 for name in FEATURE_COLUMNS}
    return {
        name: float(value / total) for name, value in zip(FEATURE_COLUMNS, abs_values, strict=True)
    }


def _linear_feature_importances(estimator: LinearRegression) -> dict[str, float]:
    return _normalize_importances(estimator.coef_)


def _xgboost_feature_importances(estimator: XGBRegressor) -> dict[str, float]:
    return _normalize_importances(estimator.feature_importances_)


def _split_xgboost_train_val(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split train rows into fit (<=2017) and validation (2018-2019) for tuning."""
    fit_rows = train[train["ano"] <= XGBOOST_VAL_CUTOFF_YEAR].copy()
    val_rows = train[train["ano"] > XGBOOST_VAL_CUTOFF_YEAR].copy()
    return fit_rows, val_rows


def _select_xgboost_max_depth(
    x_fit: pd.DataFrame,
    y_fit: pd.Series,
    x_val: pd.DataFrame,
    y_val: pd.Series,
) -> int:
    """Grid-search max_depth on internal validation; return depth with lowest RMSE."""
    if x_val.empty or y_val.empty:
        return XGBOOST_MAX_DEPTH_GRID[1]

    best_depth = XGBOOST_MAX_DEPTH_GRID[0]
    best_rmse = float("inf")

    for depth in XGBOOST_MAX_DEPTH_GRID:
        candidate = XGBRegressor(
            random_state=RANDOM_STATE,
            n_estimators=XGBOOST_N_ESTIMATORS,
            max_depth=depth,
            learning_rate=XGBOOST_LEARNING_RATE,
            n_jobs=-1,
        )
        candidate.fit(
            x_fit,
            y_fit,
            eval_set=[(x_val, y_val)],
            verbose=False,
        )
        y_val_pred = candidate.predict(x_val)
        val_rmse = float(np.sqrt(np.mean((y_val.to_numpy(dtype=float) - y_val_pred) ** 2)))
        if val_rmse < best_rmse:
            best_rmse = val_rmse
            best_depth = depth

    return best_depth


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
        feature_importances=_linear_feature_importances(estimator),
    )


def fit_ridge(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    cultura_id: int,
) -> FitResult:
    """Fit Ridge regression with TimeSeriesSplit CV on pooled train rows."""
    feature_cols = FEATURE_COLUMNS
    train_complete = _prepare_supervised(train, feature_cols)
    test_complete = _prepare_supervised(test, feature_cols)

    if train_complete.empty or test_complete.empty:
        return _empty_result(MODEL_RIDGE, cultura_id, feature_cols)

    x_train = train_complete.loc[:, feature_cols]
    y_train = train_complete[TARGET_VARIABLE]

    estimator = RidgeCV(
        alphas=list(RIDGE_ALPHAS),
        cv=TimeSeriesSplit(n_splits=RIDGE_CV_SPLITS),
    )
    estimator.fit(x_train, y_train)

    x_test = test_complete.loc[:, feature_cols]
    y_pred = estimator.predict(x_test)

    return _build_result(
        modelo=MODEL_RIDGE,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        test_complete=test_complete,
        y_pred=y_pred,
        estimator=estimator,
        feature_importances=_linear_feature_importances(estimator),
        hyperparams={"alpha": float(estimator.alpha_)},
    )


def fit_xgboost(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    cultura_id: int,
) -> FitResult:
    """Fit XGBoost with max_depth grid search and early stopping on internal validation."""
    feature_cols = FEATURE_COLUMNS
    train_complete = _prepare_supervised(train, feature_cols)
    test_complete = _prepare_supervised(test, feature_cols)

    if train_complete.empty or test_complete.empty:
        return _empty_result(MODEL_XGBOOST, cultura_id, feature_cols)

    fit_rows, val_rows = _split_xgboost_train_val(train_complete)
    if fit_rows.empty:
        fit_rows = train_complete
        val_rows = train_complete.iloc[0:0].copy()

    x_fit = fit_rows.loc[:, feature_cols]
    y_fit = fit_rows[TARGET_VARIABLE]
    x_val = val_rows.loc[:, feature_cols]
    y_val = val_rows[TARGET_VARIABLE]

    selected_depth = _select_xgboost_max_depth(x_fit, y_fit, x_val, y_val)

    estimator = XGBRegressor(
        random_state=RANDOM_STATE,
        n_estimators=XGBOOST_N_ESTIMATORS,
        max_depth=selected_depth,
        learning_rate=XGBOOST_LEARNING_RATE,
        n_jobs=-1,
        early_stopping_rounds=XGBOOST_EARLY_STOPPING_ROUNDS,
    )

    if not x_val.empty:
        estimator.fit(
            x_fit,
            y_fit,
            eval_set=[(x_val, y_val)],
            verbose=False,
        )
    else:
        estimator.set_params(early_stopping_rounds=None)
        estimator.fit(x_fit, y_fit)

    x_train = train_complete.loc[:, feature_cols]
    y_train = train_complete[TARGET_VARIABLE]
    if estimator.best_iteration is not None and estimator.best_iteration >= 0:
        final_estimator = XGBRegressor(
            random_state=RANDOM_STATE,
            n_estimators=int(estimator.best_iteration) + 1,
            max_depth=selected_depth,
            learning_rate=XGBOOST_LEARNING_RATE,
            n_jobs=-1,
        )
        final_estimator.fit(x_train, y_train)
        estimator = final_estimator

    x_test = test_complete.loc[:, feature_cols]
    y_pred = estimator.predict(x_test)

    return _build_result(
        modelo=MODEL_XGBOOST,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        test_complete=test_complete,
        y_pred=y_pred,
        estimator=estimator,
        feature_importances=_xgboost_feature_importances(estimator),
        hyperparams={
            "max_depth": selected_depth,
            "n_estimators": int(estimator.n_estimators)
            if estimator.n_estimators is not None
            else XGBOOST_N_ESTIMATORS,
        },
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
        feature_importances={"lag_1": 1.0},
    )


def fit_linear_within(
    train: pd.DataFrame,
    test: pd.DataFrame,
    *,
    cultura_id: int,
    mun_means: pd.Series | None = None,
) -> FitResult:
    """Fit OLS on municipality-demeaned target (within estimator).

    Municipality means are computed from train rows only; test predictions
    re-add the train mean for each municipality (no test leakage).
    """
    feature_cols = FEATURE_COLUMNS
    train_complete = _prepare_supervised(train, feature_cols)
    test_complete = _prepare_supervised(test, feature_cols)

    if train_complete.empty or test_complete.empty:
        return _empty_result(MODEL_LINEAR_WITHIN, cultura_id, feature_cols)

    if mun_means is None:
        mun_means = train_complete.groupby("municipio_id")[TARGET_VARIABLE].mean()

    mun_ids_train = train_complete["municipio_id"]
    mun_ids_test = test_complete["municipio_id"]
    y_train = train_complete[TARGET_VARIABLE]
    y_train_dm = y_train - mun_ids_train.map(mun_means)

    estimator = LinearRegression()
    x_train = train_complete.loc[:, feature_cols]
    estimator.fit(x_train, y_train_dm)

    x_test = test_complete.loc[:, feature_cols]
    y_pred_dm = estimator.predict(x_test)
    y_pred = y_pred_dm + mun_ids_test.map(mun_means).to_numpy(dtype=float)

    return _build_result(
        modelo=MODEL_LINEAR_WITHIN,
        cultura_id=cultura_id,
        feature_cols=feature_cols,
        test_complete=test_complete,
        y_pred=y_pred,
        estimator=estimator,
        feature_importances=_linear_feature_importances(estimator),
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
        feature_importances=None,
        hyperparams=None,
    )


def _build_result(
    *,
    modelo: str,
    cultura_id: int,
    feature_cols: tuple[str, ...],
    test_complete: pd.DataFrame,
    y_pred: np.ndarray,
    estimator: Any | None,
    feature_importances: dict[str, float] | None = None,
    hyperparams: dict[str, Any] | None = None,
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
        feature_importances=feature_importances,
        hyperparams=hyperparams,
    )
