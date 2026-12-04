"""Unit tests for CP5 temporal feature engineering."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ml.prediction.constants import TARGET_VARIABLE
from ml.prediction.features import build_prediction_features


def _make_series(
    anos: list[int],
    producao: list[float | None],
    *,
    municipio_id: int = 1,
    cultura_id: int = 1,
    area_plantada: float = 50.0,
    area_colhida: float = 48.0,
    rendimento_medio: float = 2.0,
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "municipio_id": [municipio_id] * len(anos),
            "cultura_id": [cultura_id] * len(anos),
            "ano": anos,
            TARGET_VARIABLE: producao,
            "area_plantada": [area_plantada] * len(anos),
            "area_colhida": [area_colhida] * len(anos),
            "rendimento_medio": [rendimento_medio] * len(anos),
        }
    )


def test_lag_values_match_previous_year_production() -> None:
    """lag_1 at year T must equal production at T-1."""
    raw = _make_series(
        list(range(2000, 2010)),
        [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0],
    )
    features = build_prediction_features(raw)

    row_2006 = features.loc[features["ano"] == 2006].iloc[0]
    assert row_2006["lag_1"] == pytest.approx(60.0)
    assert row_2006["lag_2"] == pytest.approx(50.0)
    assert row_2006["lag_3"] == pytest.approx(40.0)


def test_no_future_leak_in_features() -> None:
    """Features at year T must not use production from year T or later."""
    raw = _make_series(
        list(range(2000, 2010)),
        [float(i * 10) for i in range(10)],
    )
    features = build_prediction_features(raw)

    for _, row in features.iterrows():
        ano = int(row["ano"])
        history = raw.loc[raw["ano"] < ano, TARGET_VARIABLE]
        assert row["lag_1"] == pytest.approx(float(history.iloc[-1]))
        assert row["lag_2"] == pytest.approx(float(history.iloc[-2]))
        assert row["lag_3"] == pytest.approx(float(history.iloc[-3]))


def test_rolling_mean_3_uses_prior_three_years() -> None:
    """rolling_mean_3 at T is the mean of production at T-1, T-2, T-3."""
    raw = _make_series(
        list(range(2000, 2007)),
        [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0],
    )
    features = build_prediction_features(raw)

    row_2005 = features.loc[features["ano"] == 2005].iloc[0]
    assert row_2005["rolling_mean_3"] == pytest.approx((50.0 + 40.0 + 30.0) / 3)


def test_pam_lag_uses_previous_year_values() -> None:
    """PAM exogenous lags must use values from year T-1 only."""
    raw = _make_series(
        list(range(2000, 2010)),
        [float(i * 10) for i in range(10)],
        area_plantada=100.0,
    )
    features = build_prediction_features(raw)

    row_2006 = features.loc[features["ano"] == 2006].iloc[0]
    assert row_2006["area_plantada_lag_1"] == pytest.approx(100.0)
    assert row_2006["rendimento_medio_lag_1"] == pytest.approx(2.0)


def test_delta_pct_is_interannual_change() -> None:
    """delta_pct at T equals lag_1/lag_2 - 1."""
    raw = _make_series(
        list(range(2000, 2010)),
        [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0],
    )
    features = build_prediction_features(raw)

    row_2006 = features.loc[features["ano"] == 2006].iloc[0]
    assert row_2006["delta_pct"] == pytest.approx(60.0 / 50.0 - 1.0)


def test_drops_rows_with_insufficient_history() -> None:
    """First years without full lag/rolling history are excluded."""
    raw = _make_series(
        list(range(2000, 2006)),
        [10.0, 20.0, 30.0, 40.0, 50.0, 60.0],
    )
    features = build_prediction_features(raw)

    assert features["ano"].min() == 2005
    assert len(features) == 1


def test_pam_forward_fill_recover_gap() -> None:
    """Forward-fill should recover rows when PAM is null but prior years exist."""
    raw = pd.DataFrame(
        {
            "municipio_id": [1] * 8,
            "cultura_id": [1] * 8,
            "ano": list(range(2000, 2008)),
            TARGET_VARIABLE: [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0],
            "area_plantada": [100.0, np.nan, np.nan, 120.0, np.nan, np.nan, 140.0, 150.0],
            "area_colhida": [90.0] * 8,
            "rendimento_medio": [2.0] * 8,
        }
    )
    features = build_prediction_features(raw)
    row_2005 = features.loc[features["ano"] == 2005]
    row_2006 = features.loc[features["ano"] == 2006]
    assert not row_2005.empty
    assert not row_2006.empty
    # 2004 is null and 2006 is 140. The lag stays 120 from 2003, not the later value.
    assert row_2005.iloc[0]["area_plantada_lag_1"] == pytest.approx(120.0)
    # 2005 is null in the fixture. The lag at 2006 is 120 only after ffill from 2003.
    assert row_2006.iloc[0]["area_plantada_lag_1"] == pytest.approx(120.0)


def test_missing_required_columns_raises() -> None:
    """build_prediction_features requires municipio_id, cultura_id, ano and target."""
    raw = pd.DataFrame({"ano": [2000], "quantidade_produzida": [1.0]})
    with pytest.raises(ValueError, match="Missing required columns"):
        build_prediction_features(raw)
