"""Persist a fitted run beside its report without putting the binary in git."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import joblib


def write_estimator(payload: dict[str, Any], output_dir: Path) -> str:
    """Write estimator.joblib and return its sha256."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "estimator.joblib"
    joblib.dump(payload, path)
    return hashlib.sha256(path.read_bytes()).hexdigest()
