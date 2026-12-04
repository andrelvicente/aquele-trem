"""Multi-step forecast simulation for CP5 (chained degradation demo)."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from etl.constants import YEAR_MAX
from ml.prediction.constants import (
    FEATURE_COLUMNS,
    PAM_SOURCE_COLUMNS,
    TARGET_VARIABLE,
    TEST_START_YEAR,
    TRAIN_CUTOFF_YEAR,
)
from ml.prediction.features import build_prediction_features
from ml.prediction.metrics import rmse
from ml.prediction.model import FitResult, fit_linear
from ml.prediction.splitting import inject_mun_baseline

logger = logging.getLogger(__name__)


def _production_history(series: pd.DataFrame) -> dict[int, float]:
    """Map year -> production for one municipality series."""
    return {
        int(row["ano"]): float(row[TARGET_VARIABLE])
        for _, row in series.iterrows()
        if pd.notna(row[TARGET_VARIABLE])
    }


def _pam_history(series: pd.DataFrame) -> dict[int, dict[str, float]]:
    """Map year -> PAM exogenous values for one municipality series."""
    history: dict[int, dict[str, float]] = {}
    for _, row in series.iterrows():
        year = int(row["ano"])
        values: dict[str, float] = {}
        for column in PAM_SOURCE_COLUMNS:
            if pd.notna(row[column]):
                values[column] = float(row[column])
        if values:
            history[year] = values
    return history


def _build_chained_row(
    *,
    municipio_id: int,
    cultura_id: int,
    ano: int,
    history_by_year: dict[int, float],
    pam_by_year: dict[int, dict[str, float]],
    mun_baseline: float,
) -> dict[str, float | int] | None:
    """Build feature row using history dict (may include predicted values)."""
    years_before = sorted(year for year in history_by_year if year < ano)
    if len(years_before) < 5:
        return None

    lag_1 = history_by_year.get(ano - 1)
    lag_2 = history_by_year.get(ano - 2)
    lag_3 = history_by_year.get(ano - 3)
    roll3_years = [ano - 1, ano - 2, ano - 3]
    roll5_years = [ano - 1, ano - 2, ano - 3, ano - 4, ano - 5]

    if (
        lag_1 is None
        or lag_2 is None
        or lag_3 is None
        or any(history_by_year.get(year) is None for year in roll5_years)
    ):
        return None

    if lag_2 == 0.0:
        return None

    rolling_mean_3 = float(np.mean([history_by_year[year] for year in roll3_years]))
    rolling_mean_5 = float(np.mean([history_by_year[year] for year in roll5_years]))
    delta_pct = float(lag_1) / float(lag_2) - 1.0

    row: dict[str, float | int] = {
        "municipio_id": municipio_id,
        "cultura_id": cultura_id,
        "ano": ano,
        TARGET_VARIABLE: np.nan,
        "lag_1": float(lag_1),
        "lag_2": float(lag_2),
        "lag_3": float(lag_3),
        "rolling_mean_3": rolling_mean_3,
        "rolling_mean_5": rolling_mean_5,
        "delta_pct": delta_pct,
        "mun_baseline": mun_baseline,
    }

    pam_prev = pam_by_year.get(min(ano - 1, TRAIN_CUTOFF_YEAR), {})
    for column in PAM_SOURCE_COLUMNS:
        lag_col = f"{column}_lag_1"
        value = pam_prev.get(column)
        if value is None:
            return None
        row[lag_col] = value

    return row


def _chained_frame(
    crop_df: pd.DataFrame,
    *,
    cultura_id: int,
    estimator: Any,
    mun_baselines: pd.Series,
    forecast_years: list[int],
) -> pd.DataFrame:
    """One chained prediction per municipality and forecast year."""
    rows: list[dict[str, float | int]] = []
    for municipio_id in sorted(crop_df["municipio_id"].unique()):
        if municipio_id not in mun_baselines.index:
            continue

        series = (
            crop_df.loc[crop_df["municipio_id"] == municipio_id]
            .sort_values("ano")
            .reset_index(drop=True)
        )
        history_by_year = _production_history(series)
        pam_by_year = _pam_history(series)
        mun_baseline = float(mun_baselines.loc[municipio_id])

        if TRAIN_CUTOFF_YEAR not in history_by_year:
            continue

        for forecast_year in forecast_years:
            if forecast_year not in history_by_year:
                continue

            row = _build_chained_row(
                municipio_id=int(municipio_id),
                cultura_id=int(cultura_id),
                ano=int(forecast_year),
                history_by_year=history_by_year,
                pam_by_year=pam_by_year,
                mun_baseline=mun_baseline,
            )
            if row is None:
                continue

            feature_frame = pd.DataFrame([row])
            y_pred = float(estimator.predict(feature_frame.loc[:, FEATURE_COLUMNS])[0])
            rows.append(
                {
                    "municipio_id": int(municipio_id),
                    "ano": int(forecast_year),
                    "y_pred": y_pred,
                }
            )
            history_by_year[forecast_year] = y_pred

    return pd.DataFrame(rows, columns=["municipio_id", "ano", "y_pred"])


def _shared_scores(
    one_step: FitResult,
    chained: pd.DataFrame,
) -> tuple[float, float, int] | None:
    """Score both forecasts on the inner join of their municipality-year rows."""
    one = pd.DataFrame(
        {
            "municipio_id": np.asarray(one_step.municipio_ids, dtype=int),
            "ano": np.asarray(one_step.anos, dtype=int),
            "y_true": np.asarray(one_step.y_true, dtype=float),
            "y_pred_one": np.asarray(one_step.y_pred, dtype=float),
        }
    )
    if chained.empty or one.empty:
        return None
    shared = one.merge(
        chained.loc[:, ["municipio_id", "ano", "y_pred"]],
        on=["municipio_id", "ano"],
        how="inner",
    )
    if shared.empty:
        return None
    actual = shared["y_true"].to_numpy(dtype=float)
    return (
        rmse(actual, shared["y_pred_one"].to_numpy(dtype=float)),
        rmse(actual, shared["y_pred"].to_numpy(dtype=float)),
        int(len(shared)),
    )


def simulate_multistep_forecast(
    producao_df: pd.DataFrame,
    cultura_id: int,
    cultura_slug: str,
) -> dict[str, Any]:
    """Simulate chained forecasts on the test window vs oracle single-step."""
    crop_df = producao_df.loc[producao_df["cultura_id"] == cultura_id].copy()
    if crop_df.empty:
        return {
            "cultura_slug": cultura_slug,
            "skipped": True,
            "reason": "no production rows",
        }

    feat_df = build_prediction_features(crop_df)
    train = feat_df[feat_df["ano"] <= TRAIN_CUTOFF_YEAR].copy()
    test = feat_df[feat_df["ano"] >= TEST_START_YEAR].copy()
    train, test, _mun_means = inject_mun_baseline(train, test)

    if train.empty or test.empty:
        return {
            "cultura_slug": cultura_slug,
            "skipped": True,
            "reason": "insufficient rows",
        }

    mun_baselines = train.groupby("municipio_id")["mun_baseline"].first()

    single_step_result: FitResult = fit_linear(train, test, cultura_id=cultura_id)
    single_step_rmse = rmse(single_step_result.y_true, single_step_result.y_pred)

    if single_step_result.estimator is None:
        return {
            "cultura_slug": cultura_slug,
            "skipped": True,
            "reason": "model not fitted",
        }

    estimator = single_step_result.estimator
    forecast_years = sorted(int(year) for year in test["ano"].unique())
    chained = _chained_frame(
        crop_df,
        cultura_id=cultura_id,
        estimator=estimator,
        mun_baselines=mun_baselines,
        forecast_years=forecast_years,
    )
    shared = _shared_scores(single_step_result, chained)

    if shared is None:
        return {
            "cultura_slug": cultura_slug,
            "skipped": True,
            "reason": "no forecastable rows in test window",
            "single_step_rmse": single_step_rmse,
        }

    shared_single_rmse, chained_rmse, n_rows = shared
    degradation_ratio = (
        chained_rmse / shared_single_rmse if shared_single_rmse > 0 else float("nan")
    )

    return {
        "cultura_slug": cultura_slug,
        "forecast_years": forecast_years,
        "model": "linear_regression",
        "single_step_rmse": shared_single_rmse,
        "multistep_rmse": chained_rmse,
        "rmse_degradation_ratio": degradation_ratio,
        "n_forecast_rows": n_rows,
        "note": (
            f"Multi-step encadeia a produção prevista em {TEST_START_YEAR}–{YEAR_MAX}. "
            f"Área e rendimento ficam no último ano de treino ({TRAIN_CUTOFF_YEAR}). "
            "As duas RMSEs usam só as linhas presentes no one-step."
        ),
    }


def run_multistep_simulation(producao_df: pd.DataFrame) -> dict[str, Any]:
    """Run multi-step simulation for all crops and log summary table."""
    results: dict[str, Any] = {}

    for cultura_id in sorted(producao_df["cultura_id"].unique()):
        slug_row = producao_df.loc[producao_df["cultura_id"] == cultura_id, "cultura_slug"]
        cultura_slug = str(slug_row.iloc[0])
        section = simulate_multistep_forecast(producao_df, int(cultura_id), cultura_slug)
        results[cultura_slug] = section

        if section.get("skipped"):
            logger.info(
                "Multistep %s skipped: %s",
                cultura_slug,
                section.get("reason"),
            )
        else:
            logger.info(
                "Multistep %s: single_step_rmse=%.2f multistep_rmse=%.2f ratio=%.2f",
                cultura_slug,
                section["single_step_rmse"],
                section["multistep_rmse"],
                section["rmse_degradation_ratio"],
            )

    return results
