"""Tests for coffee quality metrics in the quality report."""

from __future__ import annotations

import pandas as pd

from etl.loaders.parquet_writer import build_coffee_quality_metrics


def _coffee_row(
    estado: str,
    municipio: str,
    ano: int,
    cultura: str,
    quantidade: float | None,
    area: float | None = None,
) -> dict[str, object]:
    return {
        "estado": estado,
        "municipio": municipio,
        "ano": ano,
        "cultura": cultura,
        "area_plantada": area,
        "area_colhida": None,
        "quantidade_produzida": quantidade,
        "rendimento_medio": None,
        "valor_producao": None,
    }


def test_coffee_aggregation_match() -> None:
    rows = [
        _coffee_row("MG", "A", 2000, "cafe", 100.0, 100.0),
        _coffee_row("MG", "A", 2000, "cafe_arabica", 60.0, 60.0),
        _coffee_row("MG", "A", 2000, "cafe_canephora", 40.0, 40.0),
    ]
    metrics = build_coffee_quality_metrics(pd.DataFrame(rows))
    assert metrics["aggregation_checks"] == 2
    assert metrics["aggregation_mismatches"] == 0
    assert metrics["only_total_rows"] == 0
    assert metrics["arabica_rows"] == 1
    assert metrics["canephora_rows"] == 1


def test_coffee_only_total() -> None:
    rows = [
        _coffee_row("SP", "B", 2010, "cafe", 50.0, 50.0),
        _coffee_row("SP", "B", 2010, "cafe_arabica", None),
        _coffee_row("SP", "B", 2010, "cafe_canephora", None),
    ]
    metrics = build_coffee_quality_metrics(pd.DataFrame(rows))
    assert metrics["only_total_rows"] == 1
    assert metrics["aggregation_checks"] == 0
    assert metrics["aggregation_mismatches"] == 0


def test_coffee_aggregation_mismatch() -> None:
    rows = [
        _coffee_row("MG", "C", 2015, "cafe", 100.0),
        _coffee_row("MG", "C", 2015, "cafe_arabica", 60.0),
        _coffee_row("MG", "C", 2015, "cafe_canephora", 50.0),
    ]
    metrics = build_coffee_quality_metrics(pd.DataFrame(rows))
    assert metrics["aggregation_checks"] == 1
    assert metrics["aggregation_mismatches"] == 1
