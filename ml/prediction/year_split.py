"""Year-based expanding folds for panel models."""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
from numpy.typing import NDArray


class YearExpandingSplit:
    """Validation years are strictly later than every training year in the fold."""

    def __init__(self, *, n_splits: int, year_index: int) -> None:
        self.n_splits = n_splits
        self.year_index = year_index

    def get_n_splits(
        self,
        X: NDArray[np.float64] | None = None,
        y: NDArray[np.float64] | None = None,
        groups: NDArray[np.float64] | None = None,
    ) -> int:
        del X, y, groups
        return self.n_splits

    def split(
        self,
        X: NDArray[np.float64],
        y: NDArray[np.float64] | None = None,
        groups: NDArray[np.float64] | None = None,
    ) -> Iterator[tuple[NDArray[np.intp], NDArray[np.intp]]]:
        del y, groups
        years = np.asarray(X)[:, self.year_index]
        unique = np.array(sorted(set(years.tolist())))
        if len(unique) <= self.n_splits:
            msg = "YearExpandingSplit needs more distinct years than folds"
            raise ValueError(msg)
        for val_year in unique[-self.n_splits :]:
            train_idx = np.flatnonzero(years < val_year)
            val_idx = np.flatnonzero(years == val_year)
            if len(train_idx) == 0 or len(val_idx) == 0:
                msg = f"Empty fold for validation year {val_year}"
                raise ValueError(msg)
            yield train_idx, val_idx
