"""Tests for sentinel value replacement."""

from __future__ import annotations

import math

import pandas as pd

from etl.transformers.sentinels import _clean_cell, replace_sentinels


def test_clean_cell_sentinels() -> None:
    assert _clean_cell("-") == 0.0
    assert math.isnan(_clean_cell(".."))
    assert math.isnan(_clean_cell("..."))
    assert _clean_cell("1.234,56") == 1234.56
    assert _clean_cell("100") == 100.0


def test_replace_sentinels_on_dataframe() -> None:
    df = pd.DataFrame(
        {
            "localidade": ["Cidade (MG)"],
            "2000__soja": ["-"],
            "2000__milho": [".."],
            "2001__soja": ["..."],
            "2001__milho": ["42"],
        }
    )
    result = replace_sentinels(df)
    assert result.loc[0, "2000__soja"] == 0.0
    assert math.isnan(result.loc[0, "2000__milho"])
    assert math.isnan(result.loc[0, "2001__soja"])
    assert result.loc[0, "2001__milho"] == 42.0
    assert result["localidade"].iloc[0] == "Cidade (MG)"
