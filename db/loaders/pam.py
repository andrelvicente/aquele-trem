"""Load PAM Parquet data into PostgreSQL."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, cast

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from db.constants import (
    DEFAULT_PARQUET_PATH,
    EXPECTED_CULTURA_COUNT,
    EXPECTED_MUNICIPIO_COUNT,
    EXPECTED_PRODUCAO_COUNT,
    LOADER_CHUNK_SIZE,
)
from db.loaders.seed import seed_culturas
from db.models import Cultura, Municipio, ProducaoAgricola

logger = logging.getLogger(__name__)

PRODUCAO_COLUMNS = (
    "municipio_id",
    "cultura_id",
    "ano",
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
)

MEASURE_COLUMNS = (
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
)


def _measure(value: object) -> float | None:
    """Map a missing IBGE cell to SQL NULL. PostgreSQL NaN is not NULL."""
    if value is None or bool(pd.isna(cast(Any, value))):
        return None
    if isinstance(value, int | float):
        return float(value)
    return float(str(value))


def _chunked(records: list[dict[str, object]], size: int) -> list[list[dict[str, object]]]:
    return [records[index : index + size] for index in range(0, len(records), size)]


def load_municipios(session: Session, df: pd.DataFrame) -> dict[tuple[str, str], int]:
    """Insert municipalities idempotently and return (nome, estado) to id mapping."""
    municipios = df[["municipio", "estado"]].drop_duplicates()
    records = [
        {"nome": row.municipio, "estado": row.estado} for row in municipios.itertuples(index=False)
    ]

    stmt = insert(Municipio).values(records)
    stmt = stmt.on_conflict_do_nothing(constraint="uq_municipios_nome_estado")
    session.execute(stmt)
    session.flush()

    rows = session.execute(select(Municipio.id, Municipio.nome, Municipio.estado)).all()
    mapping = {(nome, estado): municipio_id for municipio_id, nome, estado in rows}
    logger.info("Loaded %d municipios", len(mapping))
    return mapping


def _prepare_producao_records(
    df: pd.DataFrame,
    municipio_map: dict[tuple[str, str], int],
    cultura_map: dict[str, int],
) -> list[dict[str, object]]:
    """Map Parquet rows to producao_agricola insert records."""
    records: list[dict[str, object]] = []
    for row in df.itertuples(index=False):
        municipio_key = (str(row.municipio), str(row.estado))
        municipio_id = municipio_map.get(municipio_key)
        cultura_id = cultura_map.get(str(row.cultura))
        if municipio_id is None or cultura_id is None:
            msg = f"Missing FK for municipio={municipio_key}, cultura={row.cultura}"
            raise ValueError(msg)

        records.append(
            {
                "municipio_id": municipio_id,
                "cultura_id": cultura_id,
                "ano": int(cast(int, row.ano)),
                "area_plantada": _measure(row.area_plantada),
                "area_colhida": _measure(row.area_colhida),
                "quantidade_produzida": _measure(row.quantidade_produzida),
                "rendimento_medio": _measure(row.rendimento_medio),
                "valor_producao": _measure(row.valor_producao),
            }
        )
    return records


def load_producao(
    session: Session,
    df: pd.DataFrame,
    municipio_map: dict[tuple[str, str], int],
    cultura_map: dict[str, int],
    chunk_size: int = LOADER_CHUNK_SIZE,
) -> int:
    """Bulk insert production rows idempotently. Returns number of rows attempted."""
    records = _prepare_producao_records(df, municipio_map, cultura_map)
    inserted_attempts = 0

    for chunk in _chunked(records, chunk_size):
        stmt = insert(ProducaoAgricola).values(chunk)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_producao_municipio_cultura_ano",
            set_={column: getattr(stmt.excluded, column) for column in MEASURE_COLUMNS},
        )
        session.execute(stmt)
        inserted_attempts += len(chunk)

    session.flush()
    logger.info("Processed %d producao_agricola rows", inserted_attempts)
    return inserted_attempts


def validate_counts(session: Session) -> dict[str, int]:
    """Return table row counts for loader validation."""
    cultura_count = session.scalar(select(func.count()).select_from(Cultura)) or 0
    municipio_count = session.scalar(select(func.count()).select_from(Municipio)) or 0
    producao_count = session.scalar(select(func.count()).select_from(ProducaoAgricola)) or 0

    counts = {
        "culturas": cultura_count,
        "municipios": municipio_count,
        "producao_agricola": producao_count,
    }

    if cultura_count != EXPECTED_CULTURA_COUNT:
        msg = f"Expected {EXPECTED_CULTURA_COUNT} culturas, got {cultura_count}"
        raise ValueError(msg)
    if municipio_count != EXPECTED_MUNICIPIO_COUNT:
        msg = f"Expected {EXPECTED_MUNICIPIO_COUNT} municipios, got {municipio_count}"
        raise ValueError(msg)
    if producao_count != EXPECTED_PRODUCAO_COUNT:
        msg = f"Expected {EXPECTED_PRODUCAO_COUNT} producao rows, got {producao_count}"
        raise ValueError(msg)

    return counts


def load_pam_parquet(
    session: Session,
    parquet_path: Path | str = DEFAULT_PARQUET_PATH,
    *,
    validate: bool = True,
) -> dict[str, int]:
    """Load full PAM dataset from Parquet into the database."""
    path = Path(parquet_path)
    if not path.exists():
        msg = f"Parquet file not found: {path}"
        raise FileNotFoundError(msg)

    logger.info("Reading Parquet: %s", path)
    df = pd.read_parquet(path)

    cultura_map = seed_culturas(session)
    municipio_map = load_municipios(session, df)
    load_producao(session, df, municipio_map, cultura_map)

    if validate:
        return validate_counts(session)

    return {
        "culturas": session.scalar(select(func.count()).select_from(Cultura)) or 0,
        "municipios": session.scalar(select(func.count()).select_from(Municipio)) or 0,
        "producao_agricola": (
            session.scalar(select(func.count()).select_from(ProducaoAgricola)) or 0
        ),
    }
