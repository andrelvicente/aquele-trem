"""Tests for wide-to-long pivot."""

from __future__ import annotations

import pandas as pd

from etl.transformers.pivot import wide_to_long


def test_wide_to_long_melts_and_filters(wide_section_df: pd.DataFrame) -> None:
    result = wide_to_long(wide_section_df, variable_name="area_plantada")
    assert set(result.columns) == {"estado", "municipio", "ano", "cultura", "area_plantada"}
    assert len(result) == 14
    assert set(result["ano"]) == {2000, 2001}
    assert set(result["cultura"]).issubset(
        {"soja", "milho", "cafe", "cafe_arabica", "cafe_canephora"}
    )


def test_wide_to_long_includes_year_2000() -> None:
    df = pd.DataFrame(
        {
            "estado": ["MG"],
            "municipio": ["Test"],
            "2000__soja": [10.0],
        }
    )
    result = wide_to_long(df, variable_name="quantidade_produzida")
    assert result["ano"].iloc[0] == 2000


def test_wide_to_long_empty() -> None:
    df = pd.DataFrame(columns=["estado", "municipio"])
    result = wide_to_long(df, variable_name="valor_producao")
    assert result.empty
