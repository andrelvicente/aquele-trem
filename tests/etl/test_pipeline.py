"""Integration tests for the ETL pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from etl.constants import OUTPUT_COLUMNS, TARGET_CROPS, YEAR_MAX, YEAR_MIN
from etl.pipeline import run_pipeline
from tests.etl.conftest import build_mini_sidra_csv


@pytest.mark.skipif(
    not Path("data/ibge_pam_raw_dataset.csv").exists(),
    reason="Raw dataset not available",
)
def test_pipeline_on_real_data(tmp_path: Path) -> None:
    result = run_pipeline(
        raw_path="data/ibge_pam_raw_dataset.csv",
        out_dir=tmp_path,
    )
    assert not result.empty
    assert list(result.columns) == list(OUTPUT_COLUMNS)
    assert set(result["estado"]).issubset({"MG", "SP", "RJ", "ES"})
    assert result["ano"].min() == YEAR_MIN
    assert result["ano"].max() == YEAR_MAX
    assert set(result["ano"]) == set(range(YEAR_MIN, YEAR_MAX + 1))
    assert len(result) == 259_272
    assert result.duplicated(subset=["estado", "municipio", "ano", "cultura"]).sum() == 0
    assert {"cafe", "cafe_arabica", "cafe_canephora"}.issubset(set(result["cultura"]))
    assert len(TARGET_CROPS) == 6
    assert (tmp_path / "pam_sudeste.parquet").exists()
    assert (tmp_path / "quality_report.json").exists()


def test_pipeline_on_fixture(mini_sidra_csv: Path, tmp_path: Path) -> None:
    result = run_pipeline(raw_path=mini_sidra_csv, out_dir=tmp_path)

    assert not result.empty
    assert set(result["estado"]) == {"MG", "SP"}
    assert {"cafe", "cafe_arabica", "cafe_canephora"}.issubset(set(result["cultura"]))
    assert result.duplicated(subset=["estado", "municipio", "ano", "cultura"]).sum() == 0
    assert 2000 in result["ano"].unique()
    assert (tmp_path / "pam_sudeste.parquet").exists()

    loaded = pd.read_parquet(tmp_path / "pam_sudeste.parquet")
    assert len(loaded) == len(result)


def test_pipeline_keeps_2025_and_drops_2026(tmp_path: Path) -> None:
    """Years inside YEAR_MAX stay; years after the cutoff are discarded."""
    csv_path = build_mini_sidra_csv(tmp_path / "sidra_2026.csv", years=[2024, 2025, 2026])
    result = run_pipeline(raw_path=csv_path, out_dir=tmp_path / "out")

    assert set(result["ano"].unique()) == {2024, 2025}
    assert 2026 not in set(result["ano"])
