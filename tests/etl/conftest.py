"""Shared fixtures for ETL tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etl.constants import LOCATION_COL

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _crop_header() -> list[str]:
    return [
        "Café (em grão) Total",
        "Café (em grão) Arábica",
        "Café (em grão) Canephora",
        "Cana-de-açúcar",
        "Milho (em grão)",
        "Soja (em grão)",
    ]


def _build_section_rows(
    variable_label: str,
    values_by_location: dict[str, list[str]],
    years: list[int] | None = None,
) -> list[list[str]]:
    """Build one SIDRA variable section as ragged CSV rows."""
    years = years or [2000, 2001]
    crops = _crop_header()

    year_row = [LOCATION_COL]
    crop_row = [LOCATION_COL]
    for year in years:
        year_row.extend([str(year), *([""] * (len(crops) - 1))])
        crop_row.extend(crops)

    rows: list[list[str]] = [
        [f"Variável - {variable_label}"],
        [LOCATION_COL, "Ano x Produto das lavouras temporárias e permanentes"],
        year_row,
        crop_row,
    ]

    n_value_cols = len(years) * len(crops)
    for location, values in values_by_location.items():
        row = [location, *values]
        if len(row) < n_value_cols + 1:
            row.extend([""] * (n_value_cols + 1 - len(row)))
        rows.append(row[: n_value_cols + 1])

    return rows


def build_mini_sidra_csv(path: Path, years: list[int] | None = None) -> Path:
    """Write a minimal multi-state SIDRA CSV fixture with all 5 target variables."""
    municipio_a = ["100", "60", "40", "20", "30", "40", "10", "..", "...", "20", "30", "40"]
    municipio_b = ["50", "...", "...", "300", "400", "500", "-", "100", "200", "300", "400", "500"]
    locations = {
        "Minas Gerais": ["100", "60", "40", "20", "30", "40"] * 2,
        "Municipio A (MG)": municipio_a,
        "Municipio B (SP)": municipio_b,
        "Outro Estado (BA)": ["1"] * 12,
    }

    sections = [
        "Área plantada ou destinada à colheita (Hectares)",
        "Área colhida (Hectares)",
        "Quantidade produzida (Toneladas)",
        "Rendimento médio da produção (Quilogramas por Hectare)",
        "Valor da produção (Mil Reais)",
    ]

    all_rows: list[list[str]] = [
        ["Tabela 5457 - test fixture"],
    ]
    for label in sections:
        all_rows.extend(_build_section_rows(label, locations, years=years))

    max_cols = max(len(row) for row in all_rows)
    padded = [row + [""] * (max_cols - len(row)) for row in all_rows]

    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(padded)
    df.to_csv(path, sep=";", index=False, header=False, encoding="utf-8-sig")
    return path


@pytest.fixture
def mini_sidra_csv(tmp_path: Path) -> Path:
    """Minimal SIDRA CSV with MG and SP municipalities."""
    return build_mini_sidra_csv(tmp_path / "mini_sidra_5457.csv")


@pytest.fixture
def wide_section_df() -> pd.DataFrame:
    """Wide DataFrame after region filter (pre-pivot)."""
    return pd.DataFrame(
        {
            "estado": ["MG", "SP"],
            "municipio": ["Municipio A", "Municipio B"],
            "2000__soja": [100.0, 0.0],
            "2000__milho": [200.0, 300.0],
            "2000__cafe": [100.0, 50.0],
            "2000__cafe_arabica": [60.0, np.nan],
            "2000__cafe_canephora": [40.0, np.nan],
            "2001__soja": [150.0, 250.0],
            "2001__cafe": [50.0, 60.0],
        }
    )
