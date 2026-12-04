"""Chained forecast scores share the one-step rows and freeze PAM lags."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.prediction.constants import TARGET_VARIABLE, TRAIN_CUTOFF_YEAR
from ml.prediction.features import build_prediction_features
from ml.prediction.model import FitResult, fit_linear
from ml.prediction.multistep import _build_chained_row, _chained_frame, _shared_scores
from ml.prediction.splitting import inject_mun_baseline


def _panel(yield_2020: float) -> pd.DataFrame:
    rows: list[dict[str, float | int]] = []
    for ano in range(2000, 2023):
        trend = 1.0 + (ano - 2000) * 0.1
        rows.append(
            {
                "municipio_id": 1,
                "cultura_id": 1,
                "ano": ano,
                TARGET_VARIABLE: 50.0 + 20.0 * trend,
                "area_plantada": 10.0 + (ano - 2000),
                "area_colhida": 9.0 + (ano - 2000),
                "rendimento_medio": yield_2020 if ano == 2020 else trend,
            }
        )
    return pd.DataFrame(rows)


def test_shared_scores_drop_rows_outside_the_one_step_index() -> None:
    one_step = FitResult(
        modelo="linear_regression",
        cultura_id=1,
        feature_cols=("lag_1",),
        municipio_ids=np.array([1, 1]),
        anos=np.array([2020, 2021]),
        y_true=np.array([10.0, 10.0]),
        y_pred=np.array([10.0, 10.0]),
    )
    chained = pd.DataFrame(
        {
            "municipio_id": [1, 1, 1],
            "ano": [2020, 2021, 2022],
            "y_pred": [10.0, 10.0, 1000.0],
        }
    )

    shared = _shared_scores(one_step, chained)

    assert shared is not None
    single_rmse, chained_rmse, n_rows = shared
    assert n_rows == 2
    assert single_rmse == 0.0
    assert chained_rmse == 0.0


def test_observed_2020_yield_does_not_change_the_2021_chained_row() -> None:
    base = _panel(1.0 + (2020 - 2000) * 0.1)
    mutated = _panel(80.0)
    features = build_prediction_features(base)
    train = features[features["ano"] <= TRAIN_CUTOFF_YEAR].copy()
    test = features[features["ano"] >= 2020].copy()
    train, test, _means = inject_mun_baseline(train, test)
    fitted = fit_linear(train, test, cultura_id=1)
    baselines = train.groupby("municipio_id")["mun_baseline"].first()
    years = sorted(int(year) for year in test["ano"].unique())

    original = _chained_frame(
        base,
        cultura_id=1,
        estimator=fitted.estimator,
        mun_baselines=baselines,
        forecast_years=years,
    )
    changed = _chained_frame(
        mutated,
        cultura_id=1,
        estimator=fitted.estimator,
        mun_baselines=baselines,
        forecast_years=years,
    )

    original_2021 = float(original.loc[original["ano"] == 2021, "y_pred"].iloc[0])
    changed_2021 = float(changed.loc[changed["ano"] == 2021, "y_pred"].iloc[0])
    assert original_2021 == changed_2021

    history = {year: float(year) for year in range(2014, 2022)}
    pam = {
        2019: {"area_plantada": 10.0, "area_colhida": 9.0, "rendimento_medio": 2.5},
        2020: {"area_plantada": 11.0, "area_colhida": 10.0, "rendimento_medio": 80.0},
    }
    row = _build_chained_row(
        municipio_id=1,
        cultura_id=1,
        ano=2021,
        history_by_year=history,
        pam_by_year=pam,
        mun_baseline=1.0,
    )
    assert row is not None
    assert row["rendimento_medio_lag_1"] == 2.5
