"""Tests for SQLAlchemy models and constraints."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db.models import Cluster, Cultura, Municipio, ProducaoAgricola


def test_municipio_unique_nome_estado(db_session: Session) -> None:
    """Duplicate municipality names within the same state must fail."""
    db_session.add(Municipio(nome="Belo Horizonte", estado="MG"))
    db_session.add(Municipio(nome="Belo Horizonte", estado="MG"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_cultura_unique_slug(db_session: Session) -> None:
    """Duplicate crop slugs must fail."""
    db_session.add(Cultura(slug="soja", nome_display="Soja (em grão)"))
    db_session.add(Cultura(slug="soja", nome_display="Soja duplicada"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_producao_unique_natural_key(db_session: Session) -> None:
    """Duplicate production keys must fail."""
    municipio = Municipio(nome="Teste", estado="MG")
    cultura = Cultura(slug="milho", nome_display="Milho (em grão)")
    db_session.add_all([municipio, cultura])
    db_session.flush()

    db_session.add_all(
        [
            ProducaoAgricola(municipio_id=municipio.id, cultura_id=cultura.id, ano=2020),
            ProducaoAgricola(municipio_id=municipio.id, cultura_id=cultura.id, ano=2020),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_cluster_unique_run_key(db_session: Session) -> None:
    """Duplicate cluster assignment for same run must fail."""
    municipio = Municipio(nome="Cluster Test", estado="SP")
    cultura = Cultura(slug="cafe", nome_display="Café (em grão) Total")
    db_session.add_all([municipio, cultura])
    db_session.flush()

    run_id = uuid.uuid4()
    db_session.add_all(
        [
            Cluster(
                municipio_id=municipio.id,
                cultura_id=cultura.id,
                algoritmo="kmeans",
                cluster_id=1,
                run_id=run_id,
            ),
            Cluster(
                municipio_id=municipio.id,
                cultura_id=cultura.id,
                algoritmo="kmeans",
                cluster_id=2,
                run_id=run_id,
            ),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
