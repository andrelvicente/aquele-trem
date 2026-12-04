"""Sentinel value replacement for IBGE PAM data."""

from __future__ import annotations

import logging

import pandas as pd

from etl.constants import LOCATION_COL, SENTINEL_MAP

logger = logging.getLogger(__name__)


def _clean_cell(value: object) -> float | None:
    """Convert a single cell value, handling IBGE sentinels."""
    text = str(value).strip()
    if text in SENTINEL_MAP:
        mapped = SENTINEL_MAP[text]
        if mapped is None:
            return None
        return float(mapped)
    if "," in text:
        text = text.replace(".", "").replace(",", ".")
    number = pd.to_numeric(text, errors="coerce")
    if pd.isna(number):
        return None
    return float(number)


def replace_sentinels(
    df: pd.DataFrame,
    value_cols: list[str] | None = None,
) -> pd.DataFrame:
    """Replace IBGE sentinel strings with numeric equivalents in value columns."""
    if df.empty:
        return df.copy()

    result = df.copy()
    if value_cols is not None:
        cols = value_cols
    else:
        cols = [c for c in result.columns if c != LOCATION_COL]

    for col in cols:
        if col not in result.columns:
            continue
        cleaned = [_clean_cell(value) for value in result[col].tolist()]
        result[col] = pd.Series(cleaned, index=result.index, dtype=object)

    logger.debug("Replaced sentinels in %d columns", len(cols))
    return result
