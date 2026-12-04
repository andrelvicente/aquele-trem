"""Year-expanding folds do not follow municipio row order."""

from __future__ import annotations

import numpy as np

from ml.prediction.constants import FEATURE_COLUMNS, RIDGE_CV_SPLITS
from ml.prediction.year_split import YearExpandingSplit

_YEAR_INDEX = FEATURE_COLUMNS.index("ano")


def test_every_validation_year_is_after_that_folds_training_years() -> None:
    """A late year in the first rows must not train a fold that validates an earlier year."""
    late_first = [2019, 2018, 2017, 2016, 2005, 2006, 2007, 2008]
    matrix = np.zeros((len(late_first), len(FEATURE_COLUMNS)))
    matrix[:, _YEAR_INDEX] = late_first

    splitter = YearExpandingSplit(n_splits=RIDGE_CV_SPLITS, year_index=_YEAR_INDEX)
    folds = list(splitter.split(matrix))

    assert len(folds) == RIDGE_CV_SPLITS
    for train_idx, val_idx in folds:
        assert matrix[val_idx, _YEAR_INDEX].min() > matrix[train_idx, _YEAR_INDEX].max()


def test_short_series_uses_fewer_folds_than_requested() -> None:
    """Three distinct years cannot fill three folds and still keep a prior training year."""
    matrix = np.zeros((3, len(FEATURE_COLUMNS)))
    matrix[:, _YEAR_INDEX] = [2017, 2018, 2019]
    splitter = YearExpandingSplit(n_splits=RIDGE_CV_SPLITS, year_index=_YEAR_INDEX)
    folds = list(splitter.split(matrix))

    assert len(folds) == 2
    assert splitter.get_n_splits(matrix) == 2
    for train_idx, val_idx in folds:
        assert matrix[val_idx, _YEAR_INDEX].min() > matrix[train_idx, _YEAR_INDEX].max()
