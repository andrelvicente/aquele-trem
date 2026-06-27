"""Tests for Sudeste region filter."""

from __future__ import annotations

import pandas as pd

from etl.transformers.region_filter import filter_sudeste


def test_filter_sudeste_keeps_target_states() -> None:
    df = pd.DataFrame(
        {
            "localidade": [
                "Minas Gerais",
                "Municipio A (MG)",
                "Municipio B (SP)",
                "Municipio C (RJ)",
                "Municipio D (ES)",
                "Municipio E (BA)",
                "São Paulo",
            ],
            "valor": [1, 2, 3, 4, 5, 6, 7],
        }
    )
    result = filter_sudeste(df)
    assert len(result) == 4
    assert set(result["estado"]) == {"MG", "SP", "RJ", "ES"}
    assert result.loc[result["estado"] == "MG", "municipio"].iloc[0] == "Municipio A"
    assert "localidade" not in result.columns


def test_filter_sudeste_empty_input() -> None:
    df = pd.DataFrame(columns=["localidade", "valor"])
    result = filter_sudeste(df)
    assert result.empty
