"""Load production series, run prediction, and persist results."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from db.constants import LOADER_CHUNK_SIZE
from db.models import Cultura, Municipio, Predicao, ProducaoAgricola
from ml.artifacts import write_estimator
from ml.prediction.constants import (
    OUTPUT_DIR,
    PAM_SOURCE_COLUMNS,
    TARGET_ESTADO,
    TARGET_VARIABLE,
)
from ml.prediction.diagnostics import run_diagnostics
from ml.prediction.features import build_prediction_features
from ml.prediction.metrics import compute_metrics
from ml.prediction.model import (
    FitResult,
    fit_linear,
    fit_linear_within,
    fit_persistence,
    fit_ridge,
    fit_xgboost,
)
from ml.prediction.multistep import run_multistep_simulation
from ml.prediction.report import build_cultura_section, build_model_metrics, build_report_json
from ml.prediction.splitting import inject_mun_baseline, split_train_test
from ml.prediction.visualize import save_cultura_plots

logger = logging.getLogger(__name__)

_PRODUCAO_COLUMNS = (
    "municipio_id",
    "cultura_id",
    "ano",
    "quantidade_produzida",
    *PAM_SOURCE_COLUMNS,
)

_NUMERIC_COLUMNS = (
    TARGET_VARIABLE,
    *PAM_SOURCE_COLUMNS,
)


def _chunked(records: list[dict[str, object]], size: int) -> list[list[dict[str, object]]]:
    return [records[index : index + size] for index in range(0, len(records), size)]


def read_producao_series(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
) -> pd.DataFrame:
    """Read production time series for municipalities in the target state."""
    rows = session.execute(
        select(
            ProducaoAgricola.municipio_id,
            ProducaoAgricola.cultura_id,
            ProducaoAgricola.ano,
            ProducaoAgricola.quantidade_produzida,
            ProducaoAgricola.area_plantada,
            ProducaoAgricola.area_colhida,
            ProducaoAgricola.rendimento_medio,
            Cultura.slug.label("cultura_slug"),
            Cultura.nome_display.label("cultura_nome"),
        )
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == estado)
        .order_by(
            ProducaoAgricola.cultura_id,
            ProducaoAgricola.municipio_id,
            ProducaoAgricola.ano,
        )
    ).all()
    frame = pd.DataFrame(
        rows,
        columns=[*_PRODUCAO_COLUMNS, "cultura_slug", "cultura_nome"],
    )
    for column in _NUMERIC_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def build_predicao_records(
    result: FitResult,
    *,
    run_id: uuid.UUID,
    variavel: str = TARGET_VARIABLE,
) -> list[dict[str, object]]:
    """Convert FitResult test predictions into predicoes table rows."""
    records: list[dict[str, object]] = []
    for municipio_id, ano, valor_real, valor_previsto in zip(
        result.municipio_ids,
        result.anos,
        result.y_true,
        result.y_pred,
        strict=True,
    ):
        records.append(
            {
                "municipio_id": int(municipio_id),
                "cultura_id": int(result.cultura_id),
                "ano": int(ano),
                "modelo": result.modelo,
                "variavel": variavel,
                "valor_real": float(valor_real),
                "valor_previsto": float(valor_previsto),
                "run_id": run_id,
            }
        )
    return records


def upsert_predicoes(
    session: Session,
    records: list[dict[str, object]],
    chunk_size: int = LOADER_CHUNK_SIZE,
) -> int:
    """Upsert prediction rows idempotently. Returns number of rows attempted."""
    attempted = 0
    for chunk in _chunked(records, chunk_size):
        stmt = insert(Predicao).values(chunk)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_predicoes_natural_key",
            set_={
                "valor_real": stmt.excluded.valor_real,
                "valor_previsto": stmt.excluded.valor_previsto,
            },
        )
        session.execute(stmt)
        attempted += len(chunk)

    session.flush()
    return attempted


def _write_report(report: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report_path


def _predict_cultura(
    producao_df: pd.DataFrame,
    cultura_id: int,
    cultura_slug: str,
    run_id: uuid.UUID,
) -> tuple[list[dict[str, object]], dict[str, Any], dict[str, FitResult]]:
    """Run all models for one crop and return DB records plus report section."""
    crop_df = producao_df.loc[producao_df["cultura_id"] == cultura_id].copy()
    if crop_df.empty:
        return (
            [],
            build_cultura_section(
                cultura_id=cultura_id,
                cultura_slug=cultura_slug,
                train_rows=0,
                test_rows=0,
                models_metrics={},
                skipped=True,
                reason="no production rows",
            ),
            {},
        )

    feat_df = build_prediction_features(crop_df)
    train, test = split_train_test(feat_df)
    train, test, mun_means = inject_mun_baseline(train, test)

    if train.empty or test.empty:
        return (
            [],
            build_cultura_section(
                cultura_id=cultura_id,
                cultura_slug=cultura_slug,
                train_rows=len(train),
                test_rows=len(test),
                models_metrics={},
                skipped=True,
                reason="insufficient train or test rows after feature engineering",
            ),
            {},
        )

    fitters: tuple[tuple[str, Callable[..., FitResult]], ...] = (
        ("linear_regression", fit_linear),
        ("xgboost", fit_xgboost),
        ("ridge", fit_ridge),
        ("persistence", fit_persistence),
        ("linear_within", fit_linear_within),
    )

    all_records: list[dict[str, object]] = []
    models_metrics: dict[str, dict[str, Any]] = {}
    fit_results: dict[str, FitResult] = {}

    for model_name, fit_fn in fitters:
        if model_name == "linear_within":
            result = fit_fn(train, test, cultura_id=int(cultura_id), mun_means=mun_means)
        else:
            result = fit_fn(train, test, cultura_id=int(cultura_id))
        fit_results[result.modelo] = result
        metrics = compute_metrics(
            result.y_true,
            result.y_pred,
            municipio_ids=result.municipio_ids,
        )
        models_metrics[result.modelo] = build_model_metrics(
            metrics=metrics,
            feature_importances=result.feature_importances,
            hyperparams=result.hyperparams,
        )
        if result.validation_rmse is not None:
            models_metrics[result.modelo]["rmse_validacao"] = result.validation_rmse
        all_records.extend(build_predicao_records(result, run_id=run_id))

    section = build_cultura_section(
        cultura_id=int(cultura_id),
        cultura_slug=cultura_slug,
        train_rows=len(train),
        test_rows=len(test),
        models_metrics=models_metrics,
    )
    return all_records, section, fit_results


def run_prediction(
    session: Session,
    *,
    output_dir: Path = OUTPUT_DIR,
    estado: str = TARGET_ESTADO,
) -> dict[str, Any]:
    """Run prediction for every crop in the target state and persist to predicoes."""
    producao_df = read_producao_series(session, estado=estado)
    if producao_df.empty:
        msg = f"No production data found for estado={estado} — run db.loaders first"
        raise ValueError(msg)

    run_id = uuid.uuid4()
    all_records: list[dict[str, object]] = []
    culturas_report: dict[str, Any] = {}
    estimators: dict[str, dict[str, Any]] = {}
    plot_paths: list[str] = []
    plots_dir = output_dir / "plots"

    diagnostics = run_diagnostics(producao_df)
    multistep = run_multistep_simulation(producao_df)

    for cultura_id in sorted(producao_df["cultura_id"].unique()):
        slug_row = producao_df.loc[producao_df["cultura_id"] == cultura_id, "cultura_slug"]
        cultura_slug = str(slug_row.iloc[0])
        logger.info("Predicting cultura=%s (id=%d)", cultura_slug, cultura_id)

        records, section, fit_results = _predict_cultura(
            producao_df,
            int(cultura_id),
            cultura_slug,
            run_id,
        )
        all_records.extend(records)
        culturas_report[cultura_slug] = section
        estimators[cultura_slug] = {
            name: result.estimator
            for name, result in fit_results.items()
            if result.estimator is not None
        }

        best_model = section.get("best_model")
        if best_model and best_model in fit_results:
            plot_paths.extend(
                save_cultura_plots(
                    fit_results[best_model],
                    cultura_slug=cultura_slug,
                    output_dir=plots_dir,
                )
            )

    if all_records:
        upserted = upsert_predicoes(session, all_records)
        logger.info("Persisted %d prediction rows (run_id=%s)", upserted, run_id)
    else:
        upserted = 0
        logger.warning("No prediction rows to persist")

    report = build_report_json(
        run_id=run_id,
        estado=estado,
        rows_persisted=upserted,
        culturas_report=culturas_report,
        diagnostics=diagnostics,
        multistep=multistep,
    )
    if plot_paths:
        report["plots"] = plot_paths
    report["estimator_sha256"] = write_estimator(
        {"run_id": str(run_id), "culturas": estimators},
        output_dir,
    )
    report_path = _write_report(report, output_dir)
    report["report_path"] = str(report_path)
    return report
