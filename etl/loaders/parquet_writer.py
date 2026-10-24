"""Parquet writer and quality report generator."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd

from etl.constants import (
    COFFEE_AGGREGATION_TOLERANCE,
    COFFEE_CROPS,
    OUTPUT_COLUMNS,
    TARGET_CROPS,
    YEAR_MAX,
    YEAR_MIN,
)

logger = logging.getLogger(__name__)

VALUE_COLUMNS = [
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
]

COFFEE_QUALITY_VARIABLES = ("area_plantada", "quantidade_produzida")


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    """Write DataFrame to Parquet idempotently."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = df[list(OUTPUT_COLUMNS)].copy()
    ordered.to_parquet(path, index=False, engine="pyarrow")
    logger.info("Wrote %d rows to %s", len(ordered), path)


def _null_rate_pct(df: pd.DataFrame, columns: list[str]) -> float:
    if df.empty:
        return 0.0
    subset = df[columns]
    total = subset.size
    if total == 0:
        return 0.0
    null_count = int(subset.isna().sum().sum())
    return float(round(null_count / total * 100, 2))


def _pivot_coffee_variable(df: pd.DataFrame, variable: str) -> pd.DataFrame:
    """Pivot long coffee rows to wide columns per cultura for one variable."""
    coffee = df[df["cultura"].isin(COFFEE_CROPS)]
    if coffee.empty:
        return pd.DataFrame()

    return coffee.pivot_table(
        index=["estado", "municipio", "ano"],
        columns="cultura",
        values=variable,
        aggfunc="first",
    )


def build_coffee_quality_metrics(df: pd.DataFrame) -> dict[str, int]:
    """Compute coffee aggregation and coverage metrics for the quality report."""
    metrics = {
        "aggregation_checks": 0,
        "aggregation_mismatches": 0,
        "only_total_rows": 0,
        "arabica_rows": 0,
        "canephora_rows": 0,
    }
    if df.empty:
        return metrics

    coffee_df = df[df["cultura"].isin(COFFEE_CROPS)]
    metrics["arabica_rows"] = int(
        coffee_df.loc[coffee_df["cultura"] == "cafe_arabica", "quantidade_produzida"].notna().sum()
    )
    metrics["canephora_rows"] = int(
        coffee_df.loc[coffee_df["cultura"] == "cafe_canephora", "quantidade_produzida"]
        .notna()
        .sum()
    )

    checked_keys: set[tuple[str, str, int]] = set()
    for variable in COFFEE_QUALITY_VARIABLES:
        wide = _pivot_coffee_variable(df, variable)
        if wide.empty:
            continue

        for key, row in wide.iterrows():
            if not isinstance(key, tuple):
                continue
            estado, municipio, ano = key
            key_tuple = (str(estado), str(municipio), int(cast(int, ano)))

            total = row.get("cafe")
            arabica = row.get("cafe_arabica")
            canephora = row.get("cafe_canephora")

            has_total = pd.notna(total)
            has_arabica = pd.notna(arabica)
            has_canephora = pd.notna(canephora)

            if has_arabica or has_canephora:
                if has_total and has_arabica and has_canephora:
                    metrics["aggregation_checks"] += 1
                    expected = float(cast(float, arabica)) + float(cast(float, canephora))
                    if abs(float(cast(float, total)) - expected) > COFFEE_AGGREGATION_TOLERANCE:
                        metrics["aggregation_mismatches"] += 1
            elif has_total and float(cast(float, total)) > 0 and key_tuple not in checked_keys:
                metrics["only_total_rows"] += 1

            checked_keys.add(key_tuple)

    return metrics


def build_quality_report(df: pd.DataFrame) -> dict[str, Any]:
    """Build a quality report dict with global and per-state breakdown."""
    report: dict[str, Any] = {
        "total_rows": len(df),
        "year_range": [YEAR_MIN, YEAR_MAX],
        "crops": sorted(TARGET_CROPS),
        "states": {},
    }

    if df.empty:
        report["coffee"] = build_coffee_quality_metrics(df)
        return report

    for estado, group in df.groupby("estado", sort=True):
        report["states"][estado] = {
            "municipalities": int(group["municipio"].nunique()),
            "rows": len(group),
            "null_rate_pct": _null_rate_pct(group, VALUE_COLUMNS),
            "year_coverage": sorted(group["ano"].unique().tolist()),
            "crop_counts": group["cultura"].value_counts().to_dict(),
        }

    report["duplicate_keys"] = int(
        df.duplicated(subset=["estado", "municipio", "ano", "cultura"]).sum()
    )
    report["global_null_rate_pct"] = _null_rate_pct(df, VALUE_COLUMNS)

    years_present = sorted(df["ano"].unique().tolist())
    report["years_present"] = years_present
    report["years_complete"] = years_present == list(range(YEAR_MIN, YEAR_MAX + 1))
    report["coffee"] = build_coffee_quality_metrics(df)

    return report


def write_quality_report(df: pd.DataFrame, path: Path) -> dict[str, Any]:
    """Write quality report JSON and return the report dict."""
    report = build_quality_report(df)

    def _json_default(obj: object) -> object:
        if isinstance(obj, np.integer | np.floating):
            return obj.item()
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, default=_json_default),
        encoding="utf-8",
    )
    logger.info("Wrote quality report to %s", path)
    return report
