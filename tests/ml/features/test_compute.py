"""Unit tests for CP3 feature computation."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from ml.features.compute import (
    compute_cagr,
    compute_cv,
    compute_features_df,
    compute_features_for_group,
    compute_mean,
    compute_volatility,
)


def _make_group(
    anos: list[int],
    *,
    rendimento: list[float | None] | None = None,
    producao: list[float | None] | None = None,
    area: list[float | None] | None = None,
    valor: list[float | None] | None = None,
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "municipio_id": [1] * len(anos),
            "cultura_id": [1] * len(anos),
            "ano": anos,
            "rendimento_medio": rendimento or [None] * len(anos),
            "quantidade_produzida": producao or [None] * len(anos),
            "area_plantada": area or [None] * len(anos),
            "valor_producao": valor or [None] * len(anos),
        }
    )


def test_compute_features_for_group_normal_series() -> None:
    """Known series should produce expected means, CAGR, volatility and CV."""
    group = _make_group(
        [2000, 2001, 2002],
        rendimento=[10.0, 20.0, 30.0],
        producao=[100.0, 121.0, 146.41],
        area=[50.0, 60.0, 70.0],
        valor=[1000.0, 2000.0, 3000.0],
    )

    features = compute_features_for_group(group)

    assert features["produtividade_media"] == pytest.approx(20.0)
    assert features["area_media"] == pytest.approx(60.0)
    assert features["valor_medio"] == pytest.approx(2000.0)
    assert features["cagr"] == pytest.approx(0.21)
    assert features["volatilidade"] == pytest.approx(23.24, rel=1e-2)
    assert features["cv"] == pytest.approx(0.19, rel=1e-2)


def test_compute_features_for_group_single_year() -> None:
    """Single-year series cannot compute CAGR, volatility or CV."""
    group = _make_group(
        [2020],
        rendimento=[12.5],
        producao=[80.0],
        area=[40.0],
        valor=[500.0],
    )

    features = compute_features_for_group(group)

    assert features["produtividade_media"] == pytest.approx(12.5)
    assert features["area_media"] == pytest.approx(40.0)
    assert features["valor_medio"] == pytest.approx(500.0)
    assert features["cagr"] is None
    assert features["volatilidade"] is None
    assert features["cv"] is None


def test_compute_features_for_group_all_null() -> None:
    """All-null source columns should yield all-null features."""
    group = _make_group([2000, 2001, 2002])

    features = compute_features_for_group(group)

    assert all(features[column] is None for column in features)


def test_compute_cagr_ignores_non_positive_values() -> None:
    """CAGR ignores non-positive production and fits OLS on remaining years."""
    years = pd.Series([2000, 2001, 2002])
    values = pd.Series([0.0, 100.0, 121.0])

    assert compute_cagr(values, years) == pytest.approx(0.21)


def test_compute_cagr_insufficient_non_zero_values() -> None:
    """CAGR is undefined with fewer than two non-zero production values."""
    years = pd.Series([2000, 2001, 2002])
    values = pd.Series([0.0, 0.0, 100.0])

    assert compute_cagr(values, years) is None


def test_compute_mean_and_volatility_helpers() -> None:
    """Helper functions should handle empty and valid inputs."""
    series = pd.Series([1.0, 2.0, 3.0])

    assert compute_mean(series) == pytest.approx(2.0)
    assert compute_volatility(series) == pytest.approx(1.0)
    assert compute_cv(series) == pytest.approx(0.5)
    assert compute_mean(pd.Series([math.nan, math.nan])) is None


def test_compute_features_df_groups_rows() -> None:
    """DataFrame helper should emit one row per municipio/cultura pair."""
    frame = pd.concat(
        [
            _make_group(
                [2000, 2001],
                rendimento=[10.0, 20.0],
                producao=[100.0, 121.0],
                area=[5.0, 6.0],
                valor=[50.0, 60.0],
            ),
            _make_group(
                [2000, 2001],
                rendimento=[1.0, 3.0],
                producao=[10.0, 12.1],
                area=[2.0, 4.0],
                valor=[20.0, 40.0],
            ).assign(municipio_id=2),
        ],
        ignore_index=True,
    )

    result = compute_features_df(frame)

    assert len(result) == 2
    assert set(result.columns) == {
        "municipio_id",
        "cultura_id",
        "produtividade_media",
        "cagr",
        "volatilidade",
        "cv",
        "area_media",
        "valor_medio",
    }
