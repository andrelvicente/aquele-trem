"""Load computed ML features into PostgreSQL."""

from __future__ import annotations

import logging
from typing import cast

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from db.constants import EXPECTED_FEATURES_COUNT, LOADER_CHUNK_SIZE
from db.models import FeaturesMl, ProducaoAgricola
from ml.features.compute import FEATURE_COLUMNS, compute_features_df

logger = logging.getLogger(__name__)

_PRODUCAO_COLUMNS = (
    "municipio_id",
    "cultura_id",
    "ano",
    "area_plantada",
    "rendimento_medio",
    "quantidade_produzida",
    "valor_producao",
)

_NUMERIC_COLUMNS = (
    "area_plantada",
    "rendimento_medio",
    "quantidade_produzida",
    "valor_producao",
)


def _chunked(records: list[dict[str, object]], size: int) -> list[list[dict[str, object]]]:
    return [records[index : index + size] for index in range(0, len(records), size)]


def read_producao(session: Session) -> pd.DataFrame:
    """Read production time series required for feature computation."""
    rows = session.execute(
        select(
            ProducaoAgricola.municipio_id,
            ProducaoAgricola.cultura_id,
            ProducaoAgricola.ano,
            ProducaoAgricola.area_plantada,
            ProducaoAgricola.rendimento_medio,
            ProducaoAgricola.quantidade_produzida,
            ProducaoAgricola.valor_producao,
        )
    ).all()
    frame = pd.DataFrame(rows, columns=list(_PRODUCAO_COLUMNS))
    for column in _NUMERIC_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def upsert_features(
    session: Session,
    features_df: pd.DataFrame,
    chunk_size: int = LOADER_CHUNK_SIZE,
) -> int:
    """Upsert feature rows idempotently. Returns number of rows attempted."""
    records = cast(list[dict[str, object]], features_df.to_dict(orient="records"))
    attempted = 0

    for chunk in _chunked(records, chunk_size):
        stmt = insert(FeaturesMl).values(chunk)
        update_columns = {column: stmt.excluded[column] for column in FEATURE_COLUMNS}
        stmt = stmt.on_conflict_do_update(
            constraint="uq_features_municipio_cultura",
            set_=update_columns,
        )
        session.execute(stmt)
        attempted += len(chunk)

    session.flush()
    logger.info("Processed %d features_ml rows", attempted)
    return attempted


def validate_features_count(session: Session) -> int:
    """Return features_ml row count and validate against expected total."""
    count = session.scalar(select(func.count()).select_from(FeaturesMl)) or 0
    if count != EXPECTED_FEATURES_COUNT:
        msg = f"Expected {EXPECTED_FEATURES_COUNT} features_ml rows, got {count}"
        raise ValueError(msg)
    return count


def load_features(session: Session, *, validate: bool = True) -> int:
    """Compute features from producao_agricola and persist to features_ml."""
    producao_df = read_producao(session)
    if producao_df.empty:
        msg = "producao_agricola is empty — run db.loaders before ml.features"
        raise ValueError(msg)

    features_df = compute_features_df(producao_df)
    upsert_features(session, features_df)

    if validate:
        return validate_features_count(session)

    return session.scalar(select(func.count()).select_from(FeaturesMl)) or 0
