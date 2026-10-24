"""The estimator file next to a run report is addressed by sha256."""

from __future__ import annotations

import hashlib
from pathlib import Path

import joblib

from ml.artifacts import write_estimator


def test_estimator_sha256_matches_the_written_file(tmp_path: Path) -> None:
    digest = write_estimator({"run_id": "abc", "value": 1}, tmp_path)
    path = tmp_path / "estimator.joblib"
    assert digest == hashlib.sha256(path.read_bytes()).hexdigest()
    loaded = joblib.load(path)
    assert loaded["run_id"] == "abc"
