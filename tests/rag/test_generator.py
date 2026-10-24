"""Tests for RAG document generation."""

from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from db.models import Cultura, Municipio, ProducaoAgricola
from rag.documents.cluster import _profile_bits
from rag.documents.cultura import cultura_text
from rag.documents.generator import (
    _production_summary,
    build_document_metadata,
    build_document_text,
    generate_documents,
    read_producao_summary,
)
from rag.documents.glossario import glossary_documents
from rag.documents.municipio import municipio_text
from rag.documents.par import empty_pair_text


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
    assert "kg/ha" in text
    assert "sc/ha" not in text
    assert "mil" in text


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
    sample_producao_rows: list[ProducaoAgricola],
    sample_features: object,
    sample_cluster: object,
    sample_predicao: object,
) -> None:
    """End-to-end document generation must produce one row for the seeded pair."""
    documents, stats = generate_documents(db_session, estado="MG")
    by_type = stats["documents_by_type"]
    assert isinstance(by_type, dict)
    pairs = [doc for doc in documents if doc.doc_tipo == "par"]

    assert by_type["par"] == 1
    assert len(pairs) == 1
    assert "Belo Horizonte" in pairs[0].conteudo
    assert pairs[0].metadata["cluster_nome"] == "Alto rendimento"
    assert by_type["glossario"] >= 15


def test_production_summary_counts_pairs_without_production() -> None:
    """Zero-production pairs stay out of the summary but count toward pares_total."""
    frame = pd.DataFrame(
        [
            {
                "municipio_id": 1,
                "cultura_id": 1,
                "ano": 2020,
                "quantidade_produzida": 10,
            },
            {
                "municipio_id": 2,
                "cultura_id": 1,
                "ano": 2020,
                "quantidade_produzida": 0,
            },
        ]
    )

    summary = _production_summary(frame)

    assert len(summary) == 1
    assert int(summary.attrs["pares_total"]) == 2


def test_generate_documents_counts_skipped_zero_production(
    db_session: Session,
    sample_producao_rows: list[object],
    sample_cultura: Cultura,
) -> None:
    """A productive pair and a zero pair must report skipped == 1."""
    from db.models import Municipio, ProducaoAgricola

    assert sample_producao_rows

    other = Municipio(id=3100104, nome="Abadia dos Dourados", estado="MG")
    db_session.add(other)
    db_session.flush()
    db_session.add(
        ProducaoAgricola(
            municipio_id=other.id,
            cultura_id=sample_cultura.id,
            ano=2020,
            quantidade_produzida=0,
        )
    )
    db_session.flush()

    documents, stats = generate_documents(db_session, estado="MG")
    by_type = stats["documents_by_type"]
    assert isinstance(by_type, dict)

    assert by_type["par"] == 1
    assert by_type["par_sem_producao"] == 1
    assert stats["skipped"] == 1
    assert any("Abadia dos Dourados" in doc.conteudo for doc in documents)
    del sample_producao_rows


def test_read_producao_summary_skips_zero_production(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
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


def test_empty_pair_text_separates_zero_and_null() -> None:
    """A pair without production must say how many years are zero and how many are null."""
    text = empty_pair_text(
        pd.Series(
            {
                "municipio": "Abadia dos Dourados",
                "cultura_nome": "Soja (em grão)",
                "ano_min": 2000,
                "ano_max": 2025,
                "anos_zero": 2,
                "anos_nulos": 3,
            }
        )
    )

    assert "valores zero em 2 anos" in text
    assert "dado não disponível em 3 anos" in text


def test_glossary_documents_cover_the_method_notes() -> None:
    """Glossary entries have no foreign keys and include the coffee and CAGR notes."""
    documents = glossary_documents()
    text = " ".join(document.conteudo for document in documents)

    assert len(documents) >= 15
    assert all(document.doc_tipo == "glossario" for document in documents)
    assert all(document.municipio_id is None for document in documents)
    assert all(document.cultura_id is None for document in documents)
    assert "arábica" in text
    assert "log-OLS" in text


def test_municipio_text_names_dominant_crops() -> None:
    """The municipality document names the leading crop by value and by area."""
    crops = pd.DataFrame(
        [
            {
                "cultura_nome": "Soja (em grão)",
                "valor_medio": 100.0,
                "area_media": 10.0,
                "cluster_nome": "Alto",
            },
            {
                "cultura_nome": "Milho (em grão)",
                "valor_medio": 40.0,
                "area_media": 80.0,
                "cluster_nome": "Baixo",
            },
        ]
    )

    text = municipio_text("Uberlândia", crops)

    assert "dominante por valor: Soja" in text
    assert "dominante por área média plantada: Milho" in text


def test_cultura_text_weights_yield_and_notes_total_coffee() -> None:
    """State crop text uses an area-weighted yield and warns that total coffee is a sum."""
    frame = pd.DataFrame(
        [
            {
                "ano": 2000,
                "quantidade_produzida": 100.0,
                "area_colhida": 10.0,
                "rendimento_medio": 1000.0,
                "municipio": "A",
            },
            {
                "ano": 2025,
                "quantidade_produzida": 200.0,
                "area_colhida": 10.0,
                "rendimento_medio": 3000.0,
                "municipio": "B",
            },
        ]
    )

    text = cultura_text("cafe", "Café (em grão) Total", frame)

    assert "kg/ha" in text
    assert "arábica e canephora" in text


def test_cluster_profile_uses_feature_means() -> None:
    """Cluster text reports mean CAGR, CV and yield with PAM units."""
    group = pd.DataFrame(
        {"cagr": [0.02], "cv": [0.10], "produtividade_media": [3200.0]},
    )

    text = _profile_bits(group)

    assert "kg/ha" in text
    assert "CV médio" in text
