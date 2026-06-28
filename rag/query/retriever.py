"""Custom retriever over documentos_rag with pgvector cosine search."""

from __future__ import annotations

import logging

from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import DocumentoRag
from rag.config import RagSettings, get_rag_settings
from rag.store.embedder import build_embedder

logger = logging.getLogger(__name__)


class DocumentoRagRetriever(BaseRetriever):
    """Retrieve analytical documents using pgvector cosine distance."""

    def __init__(
        self,
        session: Session,
        *,
        settings: RagSettings | None = None,
        similarity_top_k: int | None = None,
    ) -> None:
        """Initialize retriever bound to an active database session."""
        super().__init__()
        self._session = session
        self._settings = settings or get_rag_settings()
        self._similarity_top_k = similarity_top_k or self._settings.rag_top_k
        self._embedder = build_embedder(self._settings)

    def _retrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        """Embed the query and return top-K similar documents."""
        query_embedding = self._embedder.get_query_embedding(query_bundle.query_str)
        rows = self._session.scalars(
            select(DocumentoRag)
            .where(DocumentoRag.embedding.is_not(None))
            .order_by(DocumentoRag.embedding.cosine_distance(query_embedding))
            .limit(self._similarity_top_k)
        ).all()

        nodes: list[NodeWithScore] = []
        for row in rows:
            metadata = dict(row.metadata_ or {})
            metadata.update(
                {
                    "municipio_id": row.municipio_id,
                    "cultura_id": row.cultura_id,
                    "documento_id": row.id,
                }
            )
            node = TextNode(
                id_=str(row.id),
                text=row.conteudo,
                metadata=metadata,
            )
            nodes.append(NodeWithScore(node=node, score=1.0))

        logger.debug("Retrieved %d documents", len(nodes))
        return nodes
