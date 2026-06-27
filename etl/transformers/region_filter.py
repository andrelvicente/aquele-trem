"""Region filter for Southeast Brazil municipalities."""

from __future__ import annotations

import logging

import pandas as pd

from etl.constants import LOCATION_COL, LOCATION_PATTERN, SUDESTE_UFS

logger = logging.getLogger(__name__)


def filter_sudeste(
    df: pd.DataFrame,
    location_col: str = LOCATION_COL,
) -> pd.DataFrame:
    """Keep only Sudeste municipality rows; extract estado and clean municipio name."""
    if df.empty:
        other_cols = list(df.columns.drop(location_col, errors="ignore"))
        return pd.DataFrame(columns=["estado", "municipio", *other_cols])

    locations = df[location_col].astype(str).str.strip()
    parsed = locations.str.extract(LOCATION_PATTERN)

    mask = parsed["estado"].isin(SUDESTE_UFS) & parsed["municipio"].notna()
    filtered = df.loc[mask].copy()
    filtered["estado"] = parsed.loc[mask, "estado"].values
    filtered["municipio"] = parsed.loc[mask, "municipio"].str.strip().values
    filtered = filtered.drop(columns=[location_col])

    logger.info(
        "Region filter: kept %d / %d rows (Sudeste municipalities)",
        len(filtered),
        len(df),
    )
    return filtered
