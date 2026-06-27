"""Wide-to-long pivot transformation for IBGE PAM data."""

from __future__ import annotations

import logging

import pandas as pd

from etl.constants import TARGET_CROPS, YEAR_MAX, YEAR_MIN

logger = logging.getLogger(__name__)


def wide_to_long(df: pd.DataFrame, variable_name: str) -> pd.DataFrame:
    """Melt a wide variable section into long format with estado, municipio, ano, cultura."""
    if df.empty:
        return pd.DataFrame(columns=["estado", "municipio", "ano", "cultura", variable_name])

    id_cols = ["estado", "municipio"]
    value_cols = [c for c in df.columns if c not in id_cols]
    if not value_cols:
        return pd.DataFrame(columns=[*id_cols, "ano", "cultura", variable_name])

    melted = df.melt(
        id_vars=id_cols,
        value_vars=value_cols,
        var_name="_col_key",
        value_name=variable_name,
    )

    parts = melted["_col_key"].str.split("__", n=1, expand=True)
    melted["ano"] = pd.to_numeric(parts[0], errors="coerce").astype("Int64")
    melted["cultura"] = parts[1]
    melted = melted.drop(columns=["_col_key"])

    melted = melted[
        melted["ano"].between(YEAR_MIN, YEAR_MAX) & melted["cultura"].isin(TARGET_CROPS)
    ]
    melted[variable_name] = pd.to_numeric(melted[variable_name], errors="coerce")
    melted["ano"] = melted["ano"].astype(int)

    logger.debug(
        "Pivot %s: %d rows (long format)",
        variable_name,
        len(melted),
    )
    return melted[["estado", "municipio", "ano", "cultura", variable_name]].reset_index(drop=True)
