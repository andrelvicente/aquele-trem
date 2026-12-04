"""Unit tests for feature preprocessing."""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.clustering.constants import CLUSTERING_FEATURE_COLUMNS
from ml.clustering.preprocess import prepare_crop_matrix


def _make_features_row(
    municipio_id: int,
    cultura_id: int,
    *,
    produtividade: float | None = 10.0,
    cagr: float | None = 0.1,
    volatilidade: float | None = 5.0,
    cv: float | None = 0.2,
    area: float | None = 100.0,
    valor: float | None = 1000.0,
) -> dict[str, object]:
    return {
        "municipio_id": municipio_id,
        "cultura_id": cultura_id,
        "produtividade_media": produtividade,
        "cagr": cagr,
        "volatilidade": volatilidade,
        "cv": cv,
        "area_media": area,
        "valor_medio": valor,
    }


def test_relative_columns_keep_a_row_with_null_area() -> None:
    """A null area drops the full matrix and stays in the relative subset."""
    frame = pd.DataFrame(
        [
            _make_features_row(1, 1, area=None),
            _make_features_row(2, 1),
        ]
    )

    full = prepare_crop_matrix(frame, cultura_id=1)
    relative = prepare_crop_matrix(
        frame,
        cultura_id=1,
        feature_columns=("produtividade_media", "cagr", "cv"),
    )

    assert full is not None
    assert full.dropped_count == 1
    assert relative is not None
    assert relative.dropped_count == 0
    assert list(relative.municipio_ids) == [1, 2]
    assert relative.feature_matrix.shape[1] == 3


def test_prepare_crop_matrix_drops_null_rows() -> None:
    """Rows with any null feature should be excluded."""
    frame = pd.DataFrame(
        [
            _make_features_row(1, 1),
            _make_features_row(2, 1, produtividade=None),
            _make_features_row(3, 1),
        ]
    )

    result = prepare_crop_matrix(frame, cultura_id=1)

    assert result is not None
    assert result.dropped_count == 1
    assert len(result.municipio_ids) == 2
    assert list(result.municipio_ids) == [1, 3]


def test_prepare_crop_matrix_scales_features() -> None:
    """Scaled matrix should have approximately zero mean per column."""
    frame = pd.DataFrame(
        [
            _make_features_row(1, 2, produtividade=10.0, area=100.0),
            _make_features_row(2, 2, produtividade=20.0, area=200.0),
            _make_features_row(3, 2, produtividade=30.0, area=300.0),
        ]
    )

    result = prepare_crop_matrix(frame, cultura_id=2)

    assert result is not None
    assert result.feature_matrix.shape == (3, len(CLUSTERING_FEATURE_COLUMNS))
    col_means = result.feature_matrix.mean(axis=0)
    assert np.allclose(col_means, 0.0, atol=1e-10)


def test_prepare_crop_matrix_returns_none_when_all_null() -> None:
    """All-null crop should return None."""
    frame = pd.DataFrame([_make_features_row(1, 3, produtividade=None)])

    assert prepare_crop_matrix(frame, cultura_id=3) is None


def test_prepare_crop_matrix_filters_by_cultura() -> None:
    """Only rows for the requested cultura_id should be included."""
    frame = pd.DataFrame(
        [
            _make_features_row(1, 1),
            _make_features_row(2, 2),
        ]
    )

    result = prepare_crop_matrix(frame, cultura_id=1)

    assert result is not None
    assert len(result.municipio_ids) == 1
    assert int(result.municipio_ids[0]) == 1
