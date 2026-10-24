"""Persist RAG documents with embeddings."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from db.constants import LOADER_CHUNK_SIZE
from rag.documents.generator import GeneratedDocument

logger = logging.getLogger(__name__)


def _chunked(records: list[dict[str, object]], size: int) -> list[list[dict[str, object]]]:
    return [records[index : index + size] for index in range(0, len(records), size)]


def build_document_records(
    documents: Sequence[GeneratedDocument],
    embeddings: Sequence[Sequence[float] | None],
) -> list[dict[str, object]]:
    """Merge generated documents with embeddings for database upsert.

    ``None`` embeddings are persisted as SQL NULL. Zero vectors are never used as a
    stand-in: cosine distance against an all-zero vector is undefined.
    """
    if len(documents) != len(embeddings):
        msg = f"Document/embedding length mismatch: {len(documents)} vs {len(embeddings)}"
        raise ValueError(msg)

    records: list[dict[str, object]] = []
    for document, embedding in zip(documents, embeddings, strict=True):
        records.append(
            {
                "municipio_id": document.municipio_id,
                "cultura_id": document.cultura_id,
                "conteudo": document.conteudo,
                "metadata_": document.metadata,
                "embedding": None if embedding is None else list(embedding),
            }
        )
    return records


def upsert_documentos(
    session: Session,
    records: list[dict[str, object]],
    chunk_size: int = LOADER_CHUNK_SIZE,
) -> int:
    """Upsert RAG documents idempotently by (municipio_id, cultura_id)."""
    from db.models import DocumentoRag

    metadata_col = DocumentoRag.__table__.c.metadata
    attempted = 0
    for chunk in _chunked(records, chunk_size):
        stmt = insert(DocumentoRag).values(chunk)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_documentos_rag_municipio_cultura",
            set_={
                "conteudo": stmt.excluded.conteudo,
                metadata_col: stmt.excluded.metadata,
                "embedding": stmt.excluded.embedding,
            },
        )
        session.execute(stmt)
        attempted += len(chunk)

    session.flush()
    return attempted


def load_documents(
    session: Session,
    documents: Sequence[GeneratedDocument],
    embeddings: Sequence[Sequence[float] | None],
) -> int:
    """Persist generated documents with embeddings."""
    records = build_document_records(documents, embeddings)
    if not records:
        logger.warning("No RAG document records to persist")
        return 0

    count = upsert_documentos(session, records)
    logger.info("Persisted %d RAG documents", count)
    return count
