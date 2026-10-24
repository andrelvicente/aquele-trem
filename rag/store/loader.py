"""Persist RAG documents with embeddings."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import CursorResult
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
                "doc_tipo": document.doc_tipo,
                "chave": document.chave,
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
            constraint="uq_documentos_rag_tipo_chave",
            set_={
                "municipio_id": stmt.excluded.municipio_id,
                "cultura_id": stmt.excluded.cultura_id,
                "conteudo": stmt.excluded.conteudo,
                metadata_col: stmt.excluded.metadata,
                "embedding": stmt.excluded.embedding,
            },
        )
        session.execute(stmt)
        attempted += len(chunk)

    session.flush()
    return attempted


def delete_stale(session: Session, doc_tipo: str, chaves_atuais: set[str]) -> int:
    """Remove documents of ``doc_tipo`` whose natural key is absent from this batch."""
    from db.models import DocumentoRag

    stmt = delete(DocumentoRag).where(DocumentoRag.doc_tipo == doc_tipo)
    if chaves_atuais:
        stmt = stmt.where(DocumentoRag.chave.not_in(sorted(chaves_atuais)))
    result = session.execute(stmt)
    session.flush()
    if isinstance(result, CursorResult):
        return int(result.rowcount or 0)
    return 0


def _delete_pair_conflicts(session: Session, records: list[dict[str, object]]) -> None:
    """Drop the other pair document that shares a natural key before insert.

    ``par`` and ``par_sem_producao`` use the same ``chave`` and the partial unique
    index allows only one row per municipality and crop.
    """
    from db.models import DocumentoRag

    chaves = [
        str(record["chave"])
        for record in records
        if record.get("doc_tipo") in {"par", "par_sem_producao"}
    ]
    if not chaves:
        return
    session.execute(
        delete(DocumentoRag).where(
            DocumentoRag.doc_tipo.in_(("par", "par_sem_producao")),
            DocumentoRag.chave.in_(chaves),
        )
    )
    session.flush()


def load_documents(
    session: Session,
    documents: Sequence[GeneratedDocument],
    embeddings: Sequence[Sequence[float] | None],
) -> int:
    """Delete stale keys, then upsert the batch by (doc_tipo, chave)."""
    records = build_document_records(documents, embeddings)
    if not records:
        logger.warning("No RAG document records to persist")
        return 0

    grouped: dict[str, list[dict[str, object]]] = {}
    for record in records:
        grouped.setdefault(str(record["doc_tipo"]), []).append(record)
    for doc_tipo, group in grouped.items():
        chaves = {str(item["chave"]) for item in group}
        delete_stale(session, doc_tipo, chaves)
    _delete_pair_conflicts(session, records)

    count = upsert_documentos(session, records)
    logger.info("Persisted %d RAG documents", count)
    return count
