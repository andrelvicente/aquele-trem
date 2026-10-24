"""Custom retriever over documentos_rag with entity-aware pgvector cosine search."""

from __future__ import annotations

import logging

from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from db.models import Cultura, DocumentoRag, Municipio
from rag.config import RagSettings, get_rag_settings
from rag.query.entities import MunicipioRef, ResolvedEntities, resolve_entities, slug_to_id
from rag.store.embedder import build_embedder

logger = logging.getLogger(__name__)


class DocumentoRagRetriever(BaseRetriever):
    """Retrieve analytical documents using pgvector cosine distance.

    Pure semantic search represents proper nouns poorly (e.g. "Uberlândia" matches
    "Urucânia"). Municipalities and crops named in the question are therefore
    resolved against the reference tables and applied as hard filters before ranking
    by vector similarity. If the filters match nothing, the retriever relaxes them.
    """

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
        self._municipios: list[MunicipioRef] | None = None
        self._cultura_ids: dict[str, int] | None = None

    def _load_catalogs(self) -> tuple[list[MunicipioRef], dict[str, int]]:
        """Load (and cache) municipality and crop reference data."""
        if self._municipios is None:
            self._municipios = [
                MunicipioRef(id=m.id, nome=m.nome, estado=m.estado)
                for m in self._session.scalars(select(Municipio)).all()
            ]
        if self._cultura_ids is None:
            self._cultura_ids = {
                c.slug: c.id for c in self._session.scalars(select(Cultura)).all()
            }
        return self._municipios, self._cultura_ids

    def _resolve(self, question: str) -> tuple[list[int], list[int]]:
        """Return (municipio_ids, cultura_ids) mentioned in the question."""
        municipios, cultura_ids = self._load_catalogs()
        entities: ResolvedEntities = resolve_entities(question, municipios, cultura_ids)
        return list(entities.municipio_ids), slug_to_id(entities.cultura_slugs, cultura_ids)

    def _search(
        self,
        query_embedding: list[float],
        *,
        municipio_ids: list[int],
        cultura_ids: list[int],
    ) -> list[DocumentoRag]:
        """Run a vector search constrained by the given entity filters."""
        stmt: Select[tuple[DocumentoRag]] = select(DocumentoRag).where(
            DocumentoRag.embedding.is_not(None)
        )
        if municipio_ids:
            stmt = stmt.where(DocumentoRag.municipio_id.in_(municipio_ids))
        if cultura_ids:
            stmt = stmt.where(DocumentoRag.cultura_id.in_(cultura_ids))
        stmt = stmt.order_by(DocumentoRag.embedding.cosine_distance(query_embedding)).limit(
            self._similarity_top_k
        )
        return list(self._session.scalars(stmt).all())

    def _retrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        """Embed the query and return top-K similar documents."""
        question = query_bundle.query_str
        query_embedding = self._embedder.get_query_embedding(question)
        municipio_ids, cultura_ids = self._resolve(question)
        logger.debug("Resolved entities: municipios=%s culturas=%s", municipio_ids, cultura_ids)

        rows: list[DocumentoRag] = []
        # Progressively relax filters: both → municipality only → crop only → none.
        attempts = [
            (municipio_ids, cultura_ids),
            (municipio_ids, []),
            ([], cultura_ids),
            ([], []),
        ]
        seen: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()
        for muni_filter, cultura_filter in attempts:
            key = (tuple(muni_filter), tuple(cultura_filter))
            if key in seen:
                continue
            seen.add(key)
            rows = self._search(
                query_embedding,
                municipio_ids=muni_filter,
                cultura_ids=cultura_filter,
            )
            if rows:
                break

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
