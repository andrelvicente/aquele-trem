"""Tests for idempotent PAM database loaders."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session

from db.constants import (
    EXPECTED_CULTURA_COUNT,
    EXPECTED_MUNICIPIO_COUNT,
    EXPECTED_PRODUCAO_COUNT,
)
from db.loaders.pam import load_municipios, load_pam_parquet, load_producao, validate_counts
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


def test_missing_measure_loads_as_null(db_session: Session) -> None:
    """A NaN or None measure is stored as SQL NULL, not PostgreSQL NaN."""
    frame = pd.DataFrame(
        [
            {
                "municipio": "Sentinel",
                "estado": "MG",
                "ano": 2000,
                "cultura": "soja",
                "area_plantada": float("nan"),
                "area_colhida": None,
                "quantidade_produzida": 10.0,
                "rendimento_medio": 1.0,
                "valor_producao": 2.0,
            }
        ]
    )
    cultura_map = seed_culturas(db_session)
    municipio_map = load_municipios(db_session, frame)
    load_producao(db_session, frame, municipio_map, cultura_map)
    db_session.commit()

    is_null = db_session.scalar(text("SELECT area_plantada IS NULL FROM producao_agricola"))
    harvested = db_session.scalar(text("SELECT area_colhida IS NULL FROM producao_agricola"))
    assert is_null is True
    assert harvested is True


def test_reload_updates_measure_without_duplicating(db_session: Session) -> None:
    """A second load with the same key writes the new number and keeps one row."""
    first = pd.DataFrame(
        [
            {
                "municipio": "Reload",
                "estado": "MG",
                "ano": 2001,
                "cultura": "milho",
                "area_plantada": 10.0,
                "area_colhida": 10.0,
                "quantidade_produzida": 10.0,
                "rendimento_medio": 1.0,
                "valor_producao": 2.0,
            }
        ]
    )
    second = first.copy()
    second["quantidade_produzida"] = 99.0
    cultura_map = seed_culturas(db_session)
    municipio_map = load_municipios(db_session, first)
    load_producao(db_session, first, municipio_map, cultura_map)
    load_producao(db_session, second, municipio_map, cultura_map)
    db_session.commit()

    stored = db_session.scalar(select(ProducaoAgricola.quantidade_produzida))
    count = db_session.scalar(select(func.count()).select_from(ProducaoAgricola))
    assert stored is not None
    assert float(stored) == 99.0
    assert count == 1


def test_seed_refreshes_display_name(db_session: Session) -> None:
    """Reloading the crop seed replaces a stale display name."""
    seed_culturas(db_session)
    db_session.execute(update(Cultura).where(Cultura.slug == "soja").values(nome_display="Antigo"))
    db_session.commit()
    seed_culturas(db_session)
    db_session.commit()

    stored = db_session.scalar(select(Cultura.nome_display).where(Cultura.slug == "soja"))
    assert stored == "Soja (em grão)"
