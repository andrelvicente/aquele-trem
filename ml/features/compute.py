"""Feature computation for CP3.

Formulas (one row per municipio/cultura, aggregated over non-null years):

- produtividade_media: mean(rendimento_medio)
- cagr: exp(slope) - 1 from OLS log-linear fit over positive quantidade_produzida
  log(V) ~ beta * (year - year_min) using all valid years
- volatilidade: std(quantidade_produzida, ddof=1)
- cv: std(quantidade_produzida, ddof=1) / mean(quantidade_produzida)
- area_media: mean(area_plantada)
- valor_medio: mean(valor_producao)
"""

from __future__ import annotations

from typing import TypedDict, cast

import numpy as np
import pandas as pd

FEATURE_COLUMNS: tuple[str, ...] = (
    "produtividade_media",
    "cagr",
    "volatilidade",
    "cv",
    "area_media",
    "valor_medio",
)

_REQUIRED_COLUMNS: frozenset[str] = frozenset(
    {
        "municipio_id",
        "cultura_id",
        "ano",
        "rendimento_medio",
        "quantidade_produzida",
        "area_plantada",
        "valor_producao",
    }
)


class FeatureRow(TypedDict):
    """Computed feature values for one municipio/cultura pair."""

    municipio_id: int
    cultura_id: int
    produtividade_media: float | None
    cagr: float | None
    volatilidade: float | None
    cv: float | None
    area_media: float | None
    valor_medio: float | None


def compute_mean(series: pd.Series) -> float | None:
    """Return arithmetic mean ignoring null values, or None when empty."""
    cleaned = series.dropna()
    if cleaned.empty:
        return None
    return float(cleaned.mean())


def compute_cagr(values: pd.Series, years: pd.Series) -> float | None:
    """Return annual growth rate from log-linear OLS over positive production years."""
    frame = pd.DataFrame({"value": values, "year": years}).dropna(subset=["value"])
    frame = frame[frame["value"] > 0]
    if len(frame) < 2:
        return None

    frame = frame.sort_values("year")
    years_arr = frame["year"].to_numpy(dtype=float)
    log_values = np.log(frame["value"].to_numpy(dtype=float))
    years_centered = years_arr - years_arr.min()
    if years_centered.max() == 0:
        return None

    slope = float(np.polyfit(years_centered, log_values, 1)[0])
    return float(np.exp(slope) - 1)


def compute_volatility(series: pd.Series) -> float | None:
    """Return sample standard deviation (ddof=1), or None with fewer than 2 values."""
    cleaned = series.dropna()
    if len(cleaned) < 2:
        return None
    return float(cleaned.std(ddof=1))


def compute_cv(series: pd.Series) -> float | None:
    """Return coefficient of variation (std/mean), or None when undefined."""
    cleaned = series.dropna()
    if len(cleaned) < 2:
        return None

    mean_value = float(cleaned.mean())
    if mean_value == 0:
        return None

    return float(cleaned.std(ddof=1) / mean_value)


def compute_features_for_group(group: pd.DataFrame) -> dict[str, float | None]:
    """Compute all six features for one (municipio_id, cultura_id) time series."""
    return {
        "produtividade_media": compute_mean(group["rendimento_medio"]),
        "cagr": compute_cagr(group["quantidade_produzida"], group["ano"]),
        "volatilidade": compute_volatility(group["quantidade_produzida"]),
        "cv": compute_cv(group["quantidade_produzida"]),
        "area_media": compute_mean(group["area_plantada"]),
        "valor_medio": compute_mean(group["valor_producao"]),
    }


def compute_features_df(producao_df: pd.DataFrame) -> pd.DataFrame:
    """Compute features for every municipio/cultura group in production data."""
    missing = _REQUIRED_COLUMNS - set(producao_df.columns)
    if missing:
        msg = f"Missing required columns: {sorted(missing)}"
        raise ValueError(msg)

    features: list[FeatureRow] = []
    grouped = producao_df.groupby(["municipio_id", "cultura_id"], sort=True)
    for (municipio_id, cultura_id), group in grouped:
        computed = compute_features_for_group(group)
        features.append(
            FeatureRow(
                municipio_id=int(cast(int, municipio_id)),
                cultura_id=int(cast(int, cultura_id)),
                produtividade_media=computed["produtividade_media"],
                cagr=computed["cagr"],
                volatilidade=computed["volatilidade"],
                cv=computed["cv"],
                area_media=computed["area_media"],
                valor_medio=computed["valor_medio"],
            )
        )

    return pd.DataFrame(features)
