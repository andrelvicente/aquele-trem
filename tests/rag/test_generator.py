"""Tests for RAG document generation."""

from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from rag.documents.generator import (
    build_document_metadata,
    build_document_text,
    generate_documents,
    read_producao_summary,
)


def test_build_document_text_mentions_crop_and_cluster() -> None:
    """Generated narrative must include crop name, CAGR and cluster label."""
    row = pd.Series(
        {
            "municipio": "Uberlândia",
            "estado": "MG",
            "cultura_nome": "Soja (em grão)",
            "cultura_slug": "soja",
            "ano_min": 2000,
            "ano_max": 2025,
            "anos_com_dados": 20,
            "producao_media": 50000.0,
            "cagr": 0.032,
            "cv": 0.18,
            "cluster_nome": "Alto rendimento",
            "valor_previsto": 52000.0,
            "produtividade_media": 55.0,
            "area_media": 900.0,
            "valor_medio": 2_000_000.0,
        }
    )

    text = build_document_text(row)

    assert "Uberlândia" in text
    assert "Soja (em grão)" in text
    assert "CAGR" in text
    assert "Alto rendimento" in text
    assert "estável" in text


def test_build_document_metadata_contains_required_keys() -> None:
    """Metadata must expose fields used for citations."""
    row = pd.Series(
        {
            "municipio": "Patrocínio",
            "estado": "MG",
            "cultura_nome": "Café (em grão) Arábica",
            "cultura_slug": "cafe_arabica",
            "ano_min": 2010,
            "ano_max": 2025,
            "anos_com_dados": 12,
            "cagr": -0.01,
            "cluster_nome": "Baixa escala",
            "cv": 0.75,
        }
    )

    metadata = build_document_metadata(row)

    assert metadata["municipio"] == "Patrocínio"
    assert metadata["cultura"] == "Café (em grão) Arábica"
    assert metadata["cagr"] == pytest.approx(-0.01)
    assert metadata["periodo"] == "2010-2025"


def test_generate_documents_from_db(
    db_session: Session,
    sample_producao_rows: list,
    sample_features: object,
    sample_cluster: object,
    sample_predicao: object,
) -> None:
    """End-to-end document generation must produce one row for the seeded pair."""
    documents, stats = generate_documents(db_session, estado="MG")

    assert stats["generated"] == 1
    assert len(documents) == 1
    assert "Belo Horizonte" in documents[0].conteudo
    assert documents[0].metadata["cluster_nome"] == "Alto rendimento"


def test_read_producao_summary_skips_zero_production(
    db_session: Session,
    sample_municipio: object,
    sample_cultura: object,
) -> None:
    """Pairs without positive production must be excluded from summaries."""
    from db.models import ProducaoAgricola

    db_session.add(
        ProducaoAgricola(
            municipio_id=sample_municipio.id,
            cultura_id=sample_cultura.id,
            ano=2020,
            quantidade_produzida=0,
        )
    )
    db_session.flush()

    summary = read_producao_summary(db_session, estado="MG")

    assert summary.empty
