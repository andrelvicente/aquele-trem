"""The reported model is the one with the lowest 2018–2019 RMSE."""

from __future__ import annotations

from ml.prediction.report import _select_best_model


def test_lowest_test_rmse_does_not_win() -> None:
    chosen = _select_best_model(
        {
            "leaky": {"rmse": 1.0, "rmse_validacao": 50.0},
            "honest": {"rmse": 99.0, "rmse_validacao": 2.0},
        }
    )
    assert chosen == "honest"


def test_model_without_validation_rmse_is_not_a_candidate() -> None:
    chosen = _select_best_model(
        {
            "unscored": {"rmse": 0.1},
            "scored": {"rmse": 10.0, "rmse_validacao": 3.0},
        }
    )
    assert chosen == "scored"
