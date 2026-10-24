"""Tests for RAG document persistence."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import Cultura, DocumentoRag, Municipio
from rag.documents.generator import GeneratedDocument
from rag.store.loader import load_documents, upsert_documentos


def test_upsert_documentos_is_idempotent(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
    zero_embedding: list[float],
) -> None:
    """Re-upserting the same municipio/cultura pair must keep a single row."""
    record = {
        "municipio_id": sample_municipio.id,
        "cultura_id": sample_cultura.id,
        "conteudo": "Texto original",
        "metadata_": {"municipio": "Belo Horizonte", "cultura": "Soja (em grão)"},
        "embedding": zero_embedding,
    }
    updated = {
        **record,
        "conteudo": "Texto atualizado",
        "metadata_": {"municipio": "Belo Horizonte", "cultura": "Soja (em grão)", "cv": 0.2},
    }

    upsert_documentos(db_session, [record])
    upsert_documentos(db_session, [updated])
    db_session.commit()

    count = db_session.scalar(select(func.count()).select_from(DocumentoRag))
    stored = db_session.scalar(
        select(DocumentoRag).where(
            DocumentoRag.municipio_id == sample_municipio.id,
            DocumentoRag.cultura_id == sample_cultura.id,
        )
    )

    assert count == 1
    assert stored is not None
    assert stored.conteudo == "Texto atualizado"
    assert stored.metadata_ is not None
    assert stored.metadata_["cv"] == 0.2


def test_load_documents_persists_embeddings(
    db_session: Session,
    sample_generated_document: GeneratedDocument,
    zero_embedding: list[float],
) -> None:
    """Loader must persist content and embedding vectors."""
    count = load_documents(db_session, [sample_generated_document], [zero_embedding])
    db_session.commit()

    stored = db_session.scalar(select(DocumentoRag))
    assert count == 1
    assert stored is not None
    assert stored.conteudo.startswith("Análise agrícola municipal")
    assert stored.embedding is not None
    assert len(stored.embedding) == 1536


def test_load_documents_accepts_null_embedding(
    db_session: Session,
    sample_generated_document: GeneratedDocument,
) -> None:
    """Missing embeddings are stored as NULL, never as a zero vector."""
    count = load_documents(db_session, [sample_generated_document], [None])
    db_session.commit()

    stored = db_session.scalar(select(DocumentoRag))
    assert count == 1
    assert stored is not None
    assert stored.embedding is None
