"""Parquet writer and quality report generator."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from etl.constants import OUTPUT_COLUMNS, TARGET_CROPS, YEAR_MAX, YEAR_MIN

logger = logging.getLogger(__name__)

VALUE_COLUMNS = [
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
]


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
    return round(null_count / total * 100, 2)


def build_quality_report(df: pd.DataFrame) -> dict[str, Any]:
    """Build a quality report dict with global and per-state breakdown."""
    report: dict[str, Any] = {
        "total_rows": len(df),
        "year_range": [YEAR_MIN, YEAR_MAX],
        "crops": sorted(TARGET_CROPS),
        "states": {},
    }

    if df.empty:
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

    return report


def write_quality_report(df: pd.DataFrame, path: Path) -> dict[str, Any]:
    """Write quality report JSON and return the report dict."""
    report = build_quality_report(df)

    def _json_default(obj: object) -> object:
        if isinstance(obj, (np.integer, np.floating)):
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
