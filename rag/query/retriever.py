"""Custom retriever over documentos_rag with entity-aware pgvector cosine search."""

from __future__ import annotations

import logging

from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode
from sqlalchemy import bindparam, select, text
from sqlalchemy.orm import Session

from db.models import Cultura, DocumentoRag, Municipio
from rag.config import RagSettings, get_rag_settings
from rag.query.entities import (
    PREFERRED_STATE,
    MunicipioRef,
    ResolvedEntities,
    normalize_text,
    resolve_entities,
    slug_to_id,
)
from rag.query.intent import QueryIntent
from rag.store.embedder import build_embedder

logger = logging.getLogger(__name__)


def filter_attempts(
    municipio_ids: list[int],
    cultura_ids: list[int],
    *,
    glossary: bool,
) -> list[tuple[list[int], list[int]]]:
    """Entity filters that may be tried. A resolved municipality is never dropped."""
    if glossary:
        return [([], [])]
    if municipio_ids:
        return [(municipio_ids, cultura_ids), (municipio_ids, [])]
    if cultura_ids:
        return [([], cultura_ids), ([], [])]
    return [([], [])]


class DocumentoRagRetriever(BaseRetriever):
    """Retrieve analytical documents using pgvector cosine distance.

    Pure semantic search represents proper nouns poorly (e.g. "Uberlândia" matches
    "Urucânia"). Municipalities and crops named in the question are therefore
    resolved against the reference tables and applied as hard filters before ranking
    by vector similarity. A resolved municipality is never dropped. Glossary search
    stays on that document type.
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
        self._nomes_fora_mg: set[str] | None = None
        self._intent_name: str | None = None

    def bind_intent(self, intent: QueryIntent | None) -> None:
        """Remember the parsed intent so glossary and cluster searches stay on type."""
        self._intent_name = None if intent is None else intent.intent

    def _load_catalogs(self) -> tuple[list[MunicipioRef], dict[str, int]]:
        """Load MG municipalities for resolution and names that exist only outside MG."""
        if self._municipios is None or self._nomes_fora_mg is None:
            rows = list(self._session.scalars(select(Municipio)).all())
            mg_rows = [row for row in rows if row.estado == PREFERRED_STATE]
            mg_names = {normalize_text(row.nome) for row in mg_rows}
            self._municipios = [
                MunicipioRef(id=row.id, nome=row.nome, estado=row.estado) for row in mg_rows
            ]
            self._nomes_fora_mg = {
                normalize_text(row.nome)
                for row in rows
                if row.estado != PREFERRED_STATE and normalize_text(row.nome) not in mg_names
            }
        if self._cultura_ids is None:
            self._cultura_ids = {c.slug: c.id for c in self._session.scalars(select(Cultura)).all()}
        return self._municipios, self._cultura_ids

    def _resolve(self, question: str) -> tuple[list[int], list[int]]:
        """Return (municipio_ids, cultura_ids) mentioned in the question.

        Café without a variant expands to the three slugs here only. SQL tools keep
        the total slug so arabica and canephora are not added twice.
        """
        municipios, cultura_ids = self._load_catalogs()
        entities: ResolvedEntities = resolve_entities(question, municipios, cultura_ids)
        slugs = list(entities.cultura_slugs)
        if "cafe" in slugs and "cafe_arabica" not in slugs and "cafe_canephora" not in slugs:
            slugs = [*slugs, "cafe_arabica", "cafe_canephora"]
        return list(entities.municipio_ids), slug_to_id(tuple(slugs), cultura_ids)

    def _doc_tipos(self) -> tuple[str, ...] | None:
        if self._intent_name == "glossario":
            return ("glossario",)
        if self._intent_name == "cluster":
            return ("cluster", "par")
        return None

    def _search(
        self,
        query_embedding: list[float],
        question: str,
        *,
        municipio_ids: list[int],
        cultura_ids: list[int],
    ) -> list[tuple[DocumentoRag, float]]:
        """Fuse vector and lexical ranks with reciprocal rank fusion.

        The returned score is the RRF value divided by ``2 / (k + 1)``, so a
        document that is first in both channels scores 1.
        """
        clauses = ["TRUE"]
        params: dict[str, object] = {
            "q": "[" + ",".join(f"{value:.8f}" for value in query_embedding) + "]",
            "t": question,
            "n": self._settings.rag_candidates,
            "k": self._settings.rag_rrf_k,
            "top_k": self._similarity_top_k,
        }
        expanding: list[str] = []
        if municipio_ids:
            clauses.append("municipio_id IN :muni_ids")
            params["muni_ids"] = list(municipio_ids)
            expanding.append("muni_ids")
        if cultura_ids:
            clauses.append("cultura_id IN :cultura_ids")
            params["cultura_ids"] = list(cultura_ids)
            expanding.append("cultura_ids")
        doc_tipos = self._doc_tipos()
        if doc_tipos is not None:
            clauses.append("doc_tipo IN :doc_tipos")
            params["doc_tipos"] = list(doc_tipos)
            expanding.append("doc_tipos")
        elif not municipio_ids:
            clauses.append("doc_tipo <> 'par_sem_producao'")
        filters = " AND ".join(clauses)
        statement = text(
            f"""
            WITH vec AS (
                SELECT id, row_number() OVER (ORDER BY embedding <=> CAST(:q AS vector)) AS rk
                FROM documentos_rag
                WHERE embedding IS NOT NULL AND {filters}
                LIMIT :n
            ),
            lex AS (
                SELECT id, row_number() OVER (
                    ORDER BY ts_rank_cd(conteudo_tsv, plainto_tsquery('portuguese', :t)) DESC
                ) AS rk
                FROM documentos_rag
                WHERE conteudo_tsv @@ plainto_tsquery('portuguese', :t) AND {filters}
                LIMIT :n
            )
            SELECT d.id AS id,
                   COALESCE(1.0 / (:k + vec.rk), 0)
                       + COALESCE(1.0 / (:k + lex.rk), 0) AS score
            FROM documentos_rag d
            LEFT JOIN vec ON vec.id = d.id
            LEFT JOIN lex ON lex.id = d.id
            WHERE vec.id IS NOT NULL OR lex.id IS NOT NULL
            ORDER BY score DESC
            LIMIT :top_k
            """
        )
        for name in expanding:
            statement = statement.bindparams(bindparam(name, expanding=True))
        scale = 2.0 / (self._settings.rag_rrf_k + 1)
        ranked = list(self._session.execute(statement, params).all())
        if not ranked:
            return []
        ids = [int(row.id) for row in ranked]
        found = {
            document.id: document
            for document in self._session.scalars(
                select(DocumentoRag).where(DocumentoRag.id.in_(ids))
            ).all()
        }
        scored: list[tuple[DocumentoRag, float]] = []
        for row in ranked:
            document = found.get(int(row.id))
            if document is None:
                continue
            score = max(0.0, min(1.0, float(row.score) / scale))
            scored.append((document, score))
        return scored

    def _retrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        """Embed the query and return top-K similar documents."""
        question = query_bundle.query_str
        query_embedding = self._embedder.get_query_embedding(question)
        municipio_ids, cultura_ids = self._resolve(question)
        logger.debug("Resolved entities: municipios=%s culturas=%s", municipio_ids, cultura_ids)

        scored_rows: list[tuple[DocumentoRag, float]] = []
        attempts = filter_attempts(
            municipio_ids,
            cultura_ids,
            glossary=self._intent_name == "glossario",
        )
        seen: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()
        for muni_filter, cultura_filter in attempts:
            key = (tuple(muni_filter), tuple(cultura_filter))
            if key in seen:
                continue
            seen.add(key)
            scored_rows = self._search(
                query_embedding,
                question,
                municipio_ids=muni_filter,
                cultura_ids=cultura_filter,
            )
            if scored_rows:
                break

        nodes: list[NodeWithScore] = []
        for row, score in scored_rows:
            metadata = dict(row.metadata_ or {})
            metadata.update(
                {
                    "municipio_id": row.municipio_id,
                    "cultura_id": row.cultura_id,
                    "documento_id": row.id,
                    "doc_tipo": row.doc_tipo,
                    "chave": row.chave,
                }
            )
            node = TextNode(
                id_=str(row.id),
                text=row.conteudo,
                metadata=metadata,
            )
            nodes.append(NodeWithScore(node=node, score=score))

        logger.debug("Retrieved %d documents", len(nodes))
        return nodes
