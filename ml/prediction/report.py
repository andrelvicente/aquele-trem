"""JSON report builder for CP5 prediction runs."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from ml.prediction.constants import (
    MODELS,
    TARGET_VARIABLE,
    TEST_START_YEAR,
    TRAIN_CUTOFF_YEAR,
)


def _select_best_model(models_metrics: dict[str, dict[str, Any]]) -> str | None:
    """Return the model with the lowest 2018–2019 RMSE. Test RMSE is not a vote."""
    candidates: list[tuple[str, float]] = []
    for model_name, metrics in models_metrics.items():
        rmse_value = metrics.get("rmse_validacao")
        if rmse_value is not None and rmse_value == rmse_value:
            candidates.append((model_name, float(rmse_value)))
    if not candidates:
        return None
    return min(candidates, key=lambda item: item[1])[0]


def build_report_json(
    *,
    run_id: uuid.UUID,
    estado: str,
    rows_persisted: int,
    culturas_report: dict[str, Any],
    diagnostics: dict[str, Any] | None = None,
    multistep: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the top-level report dict for a prediction run."""
    report: dict[str, Any] = {
        "run_id": str(run_id),
        "estado": estado,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "target_variable": TARGET_VARIABLE,
        "train_cutoff_year": TRAIN_CUTOFF_YEAR,
        "test_start_year": TEST_START_YEAR,
        "models": list(MODELS),
        "rows_persisted": rows_persisted,
        "culturas": culturas_report,
    }
    if diagnostics is not None:
        report["diagnostics"] = diagnostics
    if multistep is not None:
        report["multistep_forecast"] = multistep
    return report


def build_model_metrics(
    *,
    metrics: dict[str, float],
    feature_importances: dict[str, float] | None = None,
    hyperparams: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one model entry with metrics and optional diagnostics."""
    entry: dict[str, Any] = dict(metrics)
    if feature_importances is not None:
        entry["feature_importances"] = feature_importances
    if hyperparams is not None:
        entry["hyperparams"] = hyperparams
    return entry


def build_cultura_section(
    *,
    cultura_id: int,
    cultura_slug: str,
    train_rows: int,
    test_rows: int,
    models_metrics: dict[str, dict[str, Any]],
    skipped: bool = False,
    reason: str | None = None,
) -> dict[str, Any]:
    """Build one cultura entry for the report."""
    section: dict[str, Any] = {
        "cultura_id": cultura_id,
        "cultura_slug": cultura_slug,
        "train_rows": train_rows,
        "test_rows": test_rows,
        "models": models_metrics,
        "best_model": _select_best_model(models_metrics),
    }
    if skipped:
        section["skipped"] = True
        section["reason"] = reason
    return section
