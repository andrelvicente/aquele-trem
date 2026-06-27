"""Tests for idempotent PAM database loaders."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.constants import (
    EXPECTED_CULTURA_COUNT,
    EXPECTED_MUNICIPIO_COUNT,
    EXPECTED_PRODUCAO_COUNT,
)
from db.loaders.pam import load_pam_parquet, validate_counts
from db.loaders.seed import seed_culturas
from db.models import Cultura, Municipio, ProducaoAgricola


def test_seed_culturas_idempotent(db_session: Session) -> None:
    """Seeding culturas twice must keep exactly six rows."""
    first = seed_culturas(db_session)
    second = seed_culturas(db_session)
    db_session.commit()

    count = db_session.scalar(select(func.count()).select_from(Cultura))
    assert count == EXPECTED_CULTURA_COUNT
    assert first == second
    assert len(first) == EXPECTED_CULTURA_COUNT


def test_load_pam_parquet_counts(db_session: Session, pam_parquet_path: Path) -> None:
    """Full PAM load must match expected reference counts."""
    counts = load_pam_parquet(db_session, parquet_path=pam_parquet_path, validate=True)
    db_session.commit()

    assert counts["culturas"] == EXPECTED_CULTURA_COUNT
    assert counts["municipios"] == EXPECTED_MUNICIPIO_COUNT
    assert counts["producao_agricola"] == EXPECTED_PRODUCAO_COUNT


def test_load_pam_parquet_idempotent(db_session: Session, pam_parquet_path: Path) -> None:
    """Re-running the loader must not duplicate rows."""
    load_pam_parquet(db_session, parquet_path=pam_parquet_path, validate=True)
    db_session.commit()

    load_pam_parquet(db_session, parquet_path=pam_parquet_path, validate=True)
    db_session.commit()

    counts = validate_counts(db_session)
    assert counts["culturas"] == EXPECTED_CULTURA_COUNT
    assert counts["municipios"] == EXPECTED_MUNICIPIO_COUNT
    assert counts["producao_agricola"] == EXPECTED_PRODUCAO_COUNT


def test_producao_references(db_session: Session, pam_parquet_path: Path) -> None:
    """Every production row must reference existing municipio and cultura."""
    load_pam_parquet(db_session, parquet_path=pam_parquet_path, validate=False)
    db_session.commit()

    orphan_municipios = db_session.scalar(
        select(func.count())
        .select_from(ProducaoAgricola)
        .outerjoin(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .where(Municipio.id.is_(None))
    )
    orphan_culturas = db_session.scalar(
        select(func.count())
        .select_from(ProducaoAgricola)
        .outerjoin(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Cultura.id.is_(None))
    )

    assert orphan_municipios == 0
    assert orphan_culturas == 0
