"""Shared fixtures for RAG tests."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.orm import Session

from db.models import Cluster, Cultura, FeaturesMl, Municipio, Predicao, ProducaoAgricola
from rag.config import RagSettings
from rag.documents.generator import GeneratedDocument
from tests.db_support import db_engine, db_session, pytest_collection_modifyitems

__all__ = ["db_engine", "db_session", "pytest_collection_modifyitems"]


@pytest.fixture
def sample_cultura(db_session: Session) -> Cultura:
    """Insert a reference crop row."""
    cultura = Cultura(slug="soja", nome_display="Soja (em grão)")
    db_session.add(cultura)
    db_session.flush()
    return cultura


@pytest.fixture
def sample_municipio(db_session: Session) -> Municipio:
    """Insert a reference municipality row."""
    municipio = Municipio(id=3106200, nome="Belo Horizonte", estado="MG")
    db_session.add(municipio)
    db_session.flush()
    return municipio


@pytest.fixture
def sample_producao_rows(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> list[ProducaoAgricola]:
    """Insert production time series for one municipio/cultura pair."""
    rows = [
        ProducaoAgricola(
            municipio_id=sample_municipio.id,
            cultura_id=sample_cultura.id,
            ano=year,
            quantidade_produzida=1000 + year,
        )
        for year in range(2020, 2026)
    ]
    db_session.add_all(rows)
    db_session.flush()
    return rows


@pytest.fixture
def sample_features(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> FeaturesMl:
    """Insert engineered features for the sample pair."""
    features = FeaturesMl(
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        produtividade_media=55.0,
        cagr=0.032,
        volatilidade=120.0,
        cv=0.18,
        area_media=500.0,
        valor_medio=1_500_000.0,
    )
    db_session.add(features)
    db_session.flush()
    return features


@pytest.fixture
def sample_cluster(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> Cluster:
    """Insert a K-Means cluster assignment."""
    cluster = Cluster(
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        algoritmo="kmeans",
        cluster_id=2,
        cluster_nome="Alto rendimento",
        run_id=uuid.uuid4(),
    )
    db_session.add(cluster)
    db_session.flush()
    return cluster


@pytest.fixture
def sample_predicao(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
    sample_cluster: Cluster,
) -> Predicao:
    """Insert an XGBoost forecast for the sample pair."""
    predicao = Predicao(
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        ano=2025,
        modelo="xgboost",
        variavel="quantidade_produzida",
        valor_real=1040.0,
        valor_previsto=1100.0,
        run_id=uuid.uuid4(),
    )
    db_session.add(predicao)
    db_session.flush()
    return predicao


@pytest.fixture
def sample_generated_document(
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> GeneratedDocument:
    """Return a generated document payload without hitting the database."""
    return GeneratedDocument(
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        conteudo="Análise agrícola municipal — Belo Horizonte (MG), cultura Soja (em grão).",
        metadata={
            "municipio": "Belo Horizonte",
            "estado": "MG",
            "cultura": "Soja (em grão)",
            "cultura_slug": "soja",
            "cagr": 0.032,
            "cluster_nome": "Alto rendimento",
            "cv": 0.18,
            "anos_com_dados": 5,
            "periodo": "2020-2025",
        },
        doc_tipo="par",
        chave=f"par:{sample_municipio.id}:{sample_cultura.id}",
    )


@pytest.fixture
def rag_settings() -> RagSettings:
    """Return test RAG settings with fake API keys."""
    return RagSettings(
        LLM_PROVIDER="openai",
        OPENAI_API_KEY="test-openai-key",
        GEMINI_API_KEY="test-gemini-key",
        LLM_MODEL="gpt-4o-mini",
    )


@pytest.fixture
def zero_embedding() -> list[float]:
    """Return a deterministic zero vector matching EMBEDDING_DIM."""
    return [0.0] * 1536
