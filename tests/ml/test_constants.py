"""Smoke tests for CP0 foundation."""

from ml.constants import RANDOM_STATE


def test_random_state_is_42() -> None:
    assert RANDOM_STATE == 42
