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
        "doc_tipo": "par",
        "chave": f"par:{sample_municipio.id}:{sample_cultura.id}",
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


def test_upsert_null_fk_document_is_idempotent(db_session: Session) -> None:
    """A glossary document has no municipality or crop and stays a single row."""
    document = GeneratedDocument(
        municipio_id=None,
        cultura_id=None,
        conteudo="CAGR é a taxa log-OLS robusta do período.",
        metadata={"termo": "cagr"},
        doc_tipo="glossario",
        chave="glossario:cagr",
    )
    load_documents(db_session, [document], [None])
    load_documents(db_session, [document], [None])
    db_session.commit()

    count = db_session.scalar(
        select(func.count()).select_from(DocumentoRag).where(DocumentoRag.doc_tipo == "glossario")
    )
    assert count == 1


def test_delete_stale_removes_old_cluster_docs(db_session: Session) -> None:
    """A new cluster batch drops documents whose key is no longer generated."""
    first = GeneratedDocument(
        municipio_id=None,
        cultura_id=None,
        conteudo="Cluster antigo",
        metadata={"cluster_id": 1},
        doc_tipo="cluster",
        chave="cluster:kmeans:soja:1",
    )
    second = GeneratedDocument(
        municipio_id=None,
        cultura_id=None,
        conteudo="Cluster que permanece",
        metadata={"cluster_id": 2},
        doc_tipo="cluster",
        chave="cluster:kmeans:soja:2",
    )
    load_documents(db_session, [first, second], [None, None])
    load_documents(db_session, [second], [None])
    db_session.commit()

    stored = list(
        db_session.scalars(select(DocumentoRag).where(DocumentoRag.doc_tipo == "cluster"))
    )
    assert [row.chave for row in stored] == ["cluster:kmeans:soja:2"]


def test_pair_type_switch_does_not_violate_partial_index(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> None:
    """Moving a pair from par_sem_producao to par leaves a single row."""
    chave = f"par:{sample_municipio.id}:{sample_cultura.id}"
    empty = GeneratedDocument(
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        conteudo="Sem produção",
        metadata={},
        doc_tipo="par_sem_producao",
        chave=chave,
    )
    productive = GeneratedDocument(
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        conteudo="Com produção",
        metadata={},
        doc_tipo="par",
        chave=chave,
    )
    load_documents(db_session, [empty], [None])
    load_documents(db_session, [productive], [None])
    db_session.commit()

    stored = list(db_session.scalars(select(DocumentoRag)))
    assert len(stored) == 1
    assert stored[0].doc_tipo == "par"
    assert stored[0].conteudo == "Com produção"
