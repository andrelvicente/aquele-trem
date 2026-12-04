"""Coffee diagnostics follow the crop slug, not a fixed cultura id."""

from __future__ import annotations

import pandas as pd

from ml.prediction.constants import TARGET_VARIABLE
from ml.prediction.diagnostics import diagnose_coffee_train_test_inversion


def test_coffee_sections_use_slug_when_ids_are_not_2_3_4() -> None:
    rows: list[dict[str, float | int | str]] = []
    for cultura_id, slug in ((10, "cafe"), (11, "cafe_arabica"), (12, "cafe_canephora")):
        for ano in range(2000, 2010):
            rows.append(
                {
                    "municipio_id": 1,
                    "cultura_id": cultura_id,
                    "cultura_slug": slug,
                    "ano": ano,
                    TARGET_VARIABLE: float(ano),
                    "area_plantada": 10.0,
                    "area_colhida": 9.0,
                    "rendimento_medio": 2.0,
                }
            )

    report = diagnose_coffee_train_test_inversion(pd.DataFrame(rows))

    assert set(report["coffee_culturas"]) == {"cafe", "cafe_arabica", "cafe_canephora"}
    assert report["coffee_culturas"]["cafe"]["cultura_id"] == 10
    assert report["coffee_culturas"]["cafe_canephora"]["cultura_id"] == 12
