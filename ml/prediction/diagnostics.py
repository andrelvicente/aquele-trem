"""Diagnostics for CP5 prediction data coverage and train/test imbalance."""

from __future__ import annotations

from typing import Any, cast

import pandas as pd

from etl.constants import COFFEE_CROPS, YEAR_MAX
from ml.prediction.constants import TEST_START_YEAR, TRAIN_CUTOFF_YEAR
from ml.prediction.features import build_prediction_features


def count_raw_rows_by_year(producao_df: pd.DataFrame, cultura_id: int) -> dict[int, int]:
    """Count raw production rows per year for one crop."""
    crop = producao_df.loc[producao_df["cultura_id"] == cultura_id]
    counts = crop.groupby("ano").size()
    return {int(cast(int, year)): int(count) for year, count in counts.items()}


def count_feature_rows_by_year(producao_df: pd.DataFrame, cultura_id: int) -> dict[int, int]:
    """Count feature-complete rows per year after lag/rolling engineering."""
    crop = producao_df.loc[producao_df["cultura_id"] == cultura_id]
    if crop.empty:
        return {}
    feat_df = build_prediction_features(crop)
    counts = feat_df.groupby("ano").size()
    return {int(cast(int, year)): int(count) for year, count in counts.items()}


def diagnose_cultura_coverage(
    producao_df: pd.DataFrame,
    cultura_id: int,
    cultura_slug: str,
) -> dict[str, Any]:
    """Summarize raw vs feature row counts and train/test split for one crop."""
    raw_by_year = count_raw_rows_by_year(producao_df, cultura_id)
    feature_by_year = count_feature_rows_by_year(producao_df, cultura_id)

    train_years = {
        year: count for year, count in feature_by_year.items() if year <= TRAIN_CUTOFF_YEAR
    }
    test_years = {year: count for year, count in feature_by_year.items() if year >= TEST_START_YEAR}

    train_rows = sum(train_years.values())
    test_rows = sum(test_years.values())

    missing_train_years = [
        year
        for year, count in raw_by_year.items()
        if year <= TRAIN_CUTOFF_YEAR and feature_by_year.get(year, 0) == 0
    ]

    return {
        "cultura_id": cultura_id,
        "cultura_slug": cultura_slug,
        "raw_rows_total": int(producao_df.loc[producao_df["cultura_id"] == cultura_id].shape[0]),
        "feature_rows_total": sum(feature_by_year.values()),
        "train_rows": train_rows,
        "test_rows": test_rows,
        "train_lt_test": train_rows < test_rows,
        "raw_rows_by_year": raw_by_year,
        "feature_rows_by_year": feature_by_year,
        "train_years_with_zero_features": missing_train_years,
    }


def diagnose_coffee_train_test_inversion(producao_df: pd.DataFrame) -> dict[str, Any]:
    """Compare café total vs arábica/canephora to explain train < test inversion."""
    present = producao_df.loc[:, ["cultura_id", "cultura_slug"]].drop_duplicates()
    present = present.loc[present["cultura_slug"].isin(COFFEE_CROPS)]
    sections: dict[str, Any] = {}
    for row in present.itertuples(index=False):
        slug = str(row.cultura_slug)
        sections[slug] = diagnose_cultura_coverage(
            producao_df, int(cast(int, row.cultura_id)), slug
        )

    arabica = sections["cafe_arabica"]
    canephora = sections["cafe_canephora"]

    explanation = (
        "Café arábica e canephora possuem registros brutos em todos os anos, "
        "mas quantidade_produzida é nula/zero antes de ~2017 em muitos municípios, "
        "impossibilitando lags completos. Após engenharia de features, "
        f"apenas 2017–{TRAIN_CUTOFF_YEAR} têm linhas de treino suficientes para lags completos, "
        f"enquanto o teste cobre {TEST_START_YEAR}–{YEAR_MAX}."
    )

    return {
        "coffee_culturas": sections,
        "train_test_inversion_detected": (arabica["train_lt_test"] or canephora["train_lt_test"]),
        "explanation": explanation,
    }


def run_diagnostics(producao_df: pd.DataFrame) -> dict[str, Any]:
    """Run full CP5 diagnostics on production data."""
    coffee = diagnose_coffee_train_test_inversion(producao_df)
    coverage_by_cultura: dict[str, Any] = {}

    for cultura_id in sorted(producao_df["cultura_id"].unique()):
        slug_row = producao_df.loc[producao_df["cultura_id"] == cultura_id, "cultura_slug"]
        cultura_slug = str(slug_row.iloc[0])
        coverage_by_cultura[cultura_slug] = diagnose_cultura_coverage(
            producao_df,
            int(cultura_id),
            cultura_slug,
        )

    return {
        "coffee_train_test_inversion": coffee,
        "coverage_by_cultura": coverage_by_cultura,
    }
