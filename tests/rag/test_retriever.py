"""Tests for entity-aware pgvector retrieval."""

from __future__ import annotations

import math

import pytest
from sqlalchemy.orm import Session

from db.models import Cultura, DocumentoRag, Municipio
from rag.config import RagSettings
from rag.query.retriever import DocumentoRagRetriever


def _unit(index: int) -> list[float]:
    """Return a 1536-d unit vector with a single 1 at ``index``."""
    vector = [0.0] * 1536
    vector[index] = 1.0
    return vector


def _blend(left: list[float], right: list[float]) -> list[float]:
    """Return the normalized sum of two orthogonal unit vectors."""
    scale = math.sqrt(2.0)
    return [(a + b) / scale for a, b in zip(left, right, strict=True)]


class _FixedEmbedder:
    """Embedder that always returns the same query vector."""

    def __init__(self, vector: list[float]) -> None:
        self._vector = vector

    def get_query_embedding(self, query: str) -> list[float]:
        del query
        return self._vector


def test_catalog_keeps_mg_and_tracks_names_only_outside_mg(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolution catalog is MG-only; names absent from MG are tracked separately."""
    db_session.add_all(
        [
            Municipio(id=3106200, nome="Belo Horizonte", estado="MG"),
            Municipio(id=3509502, nome="Campinas", estado="SP"),
            Municipio(id=3550308, nome="São Paulo", estado="SP"),
        ]
    )
    db_session.flush()
    monkeypatch.setattr(
        "rag.query.retriever.build_embedder",
        lambda settings=None: _FixedEmbedder(_unit(0)),
    )

    retriever = DocumentoRagRetriever(db_session, settings=rag_settings)
    municipios, _culturas = retriever._load_catalogs()

    assert [item.nome for item in municipios] == ["Belo Horizonte"]
    assert retriever._nomes_fora_mg == {"campinas", "sao paulo"}


def test_retrieve_orders_by_cosine_similarity(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Closer embeddings rank first and scores stay inside [0, 1]."""
    municipio = Municipio(id=3106200, nome="Belo Horizonte", estado="MG")
    culturas = [
        Cultura(slug="soja", nome_display="Soja (em grão)"),
        Cultura(slug="milho", nome_display="Milho (em grão)"),
        Cultura(slug="cafe", nome_display="Café (em grão) Total"),
    ]
    db_session.add(municipio)
    db_session.add_all(culturas)
    db_session.flush()

    query = _unit(0)
    orthogonal = _unit(1)
    middle = _blend(query, orthogonal)
    payloads = [
        ("doc-ortogonal", culturas[1], orthogonal),
        ("doc-igual", culturas[0], query),
        ("doc-meio", culturas[2], middle),
    ]
    for label, cultura, vector in payloads:
        db_session.add(
            DocumentoRag(
                municipio_id=municipio.id,
                cultura_id=cultura.id,
                doc_tipo="par",
                chave=f"par:{municipio.id}:{cultura.id}",
                conteudo=label,
                metadata_={"marcador": label},
                embedding=vector,
            )
        )
    db_session.commit()

    monkeypatch.setattr(
        "rag.query.retriever.build_embedder",
        lambda settings=None: _FixedEmbedder(query),
    )
    retriever = DocumentoRagRetriever(db_session, settings=rag_settings)
    nodes = retriever.retrieve("tendencia geral da producao agricola")

    labels = [node.node.metadata["marcador"] for node in nodes]
    scores = [float(node.score or 0.0) for node in nodes]
    assert labels == ["doc-igual", "doc-meio", "doc-ortogonal"]
    assert scores[0] > scores[1] > scores[2]
    assert all(0.0 <= score <= 1.0 for score in scores)
    assert scores[0] == pytest.approx(1.0)
    assert scores[2] == pytest.approx(0.0)
