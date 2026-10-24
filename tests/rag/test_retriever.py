"""Tests for entity-aware pgvector retrieval."""

from __future__ import annotations

import math

import pytest
from sqlalchemy.orm import Session

from db.models import Cultura, DocumentoRag, Municipio
from rag.config import RagSettings
from rag.query.intent import QueryIntent
from rag.query.retriever import DocumentoRagRetriever, filter_attempts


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
    k = rag_settings.rag_rrf_k
    scale = 2.0 / (k + 1)
    assert labels == ["doc-igual", "doc-meio", "doc-ortogonal"]
    assert scores[0] > scores[1] > scores[2]
    assert all(0.0 <= score <= 1.0 for score in scores)
    assert scores[0] == pytest.approx((1.0 / (k + 1)) / scale)


def _retriever(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
    vector: list[float],
) -> DocumentoRagRetriever:
    monkeypatch.setattr(
        "rag.query.retriever.build_embedder",
        lambda settings=None: _FixedEmbedder(vector),
    )
    return DocumentoRagRetriever(db_session, settings=rag_settings)


def test_lexical_only_when_embeddings_null(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A document with a NULL embedding is still found by the lexical channel."""
    db_session.add(
        DocumentoRag(
            municipio_id=None,
            cultura_id=None,
            doc_tipo="glossario",
            chave="glossario:soja",
            conteudo="producao de soja no municipio",
            metadata_={"marcador": "lexico"},
            embedding=None,
        )
    )
    db_session.commit()
    retriever = _retriever(db_session, rag_settings, monkeypatch, _unit(0))

    nodes = retriever.retrieve("producao de soja no municipio")

    assert [node.node.metadata["marcador"] for node in nodes] == ["lexico"]


def test_rrf_prefers_doc_present_in_both_channels(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A document ranked by both channels outranks a nearer vector-only neighbor."""
    municipio = Municipio(id=3106200, nome="Belo Horizonte", estado="MG")
    soja = Cultura(slug="soja", nome_display="Soja (em grão)")
    milho = Cultura(slug="milho", nome_display="Milho (em grão)")
    db_session.add_all([municipio, soja, milho])
    db_session.flush()
    query = _unit(0)
    db_session.add_all(
        [
            DocumentoRag(
                municipio_id=municipio.id,
                cultura_id=soja.id,
                doc_tipo="par",
                chave=f"par:{municipio.id}:{soja.id}",
                conteudo="texto sem os termos da busca",
                metadata_={"marcador": "so-vetor"},
                embedding=query,
            ),
            DocumentoRag(
                municipio_id=municipio.id,
                cultura_id=milho.id,
                doc_tipo="par",
                chave=f"par:{municipio.id}:{milho.id}",
                conteudo="coeficiente de variacao da serie historica",
                metadata_={"marcador": "ambos"},
                embedding=_unit(1),
            ),
        ]
    )
    db_session.commit()
    retriever = _retriever(db_session, rag_settings, monkeypatch, query)

    nodes = retriever.retrieve("coeficiente de variacao da serie historica")

    assert nodes[0].node.metadata["marcador"] == "ambos"


def test_relaxed_search_excludes_par_sem_producao(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dropping the municipality filter must not surface empty-pair documents."""
    municipio = Municipio(id=3106200, nome="Belo Horizonte", estado="MG")
    soja = Cultura(slug="soja", nome_display="Soja (em grão)")
    milho = Cultura(slug="milho", nome_display="Milho (em grão)")
    db_session.add_all([municipio, soja, milho])
    db_session.flush()
    query = _unit(0)
    db_session.add_all(
        [
            DocumentoRag(
                municipio_id=municipio.id,
                cultura_id=soja.id,
                doc_tipo="par_sem_producao",
                chave=f"par:{municipio.id}:{soja.id}",
                conteudo="sem producao de soja",
                metadata_={"marcador": "vazio"},
                embedding=query,
            ),
            DocumentoRag(
                municipio_id=municipio.id,
                cultura_id=milho.id,
                doc_tipo="par",
                chave=f"par:{municipio.id}:{milho.id}",
                conteudo="producao de milho",
                metadata_={"marcador": "par"},
                embedding=_unit(1),
            ),
        ]
    )
    db_session.commit()
    retriever = _retriever(db_session, rag_settings, monkeypatch, query)

    nodes = retriever.retrieve("panorama geral da safra")

    labels = [node.node.metadata["marcador"] for node in nodes]
    assert labels == ["par"]


def test_glossary_intent_restricts_doc_tipo(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A glossary question does not return a nearer pair document."""
    municipio = Municipio(id=3106200, nome="Belo Horizonte", estado="MG")
    soja = Cultura(slug="soja", nome_display="Soja (em grão)")
    db_session.add_all([municipio, soja])
    db_session.flush()
    query = _unit(0)
    db_session.add_all(
        [
            DocumentoRag(
                municipio_id=municipio.id,
                cultura_id=soja.id,
                doc_tipo="par",
                chave=f"par:{municipio.id}:{soja.id}",
                conteudo="par de soja",
                metadata_={"marcador": "par"},
                embedding=query,
            ),
            DocumentoRag(
                municipio_id=None,
                cultura_id=None,
                doc_tipo="glossario",
                chave="glossario:cagr",
                conteudo="cagr log ols robusto",
                metadata_={"marcador": "glossario"},
                embedding=_unit(1),
            ),
        ]
    )
    db_session.commit()
    retriever = _retriever(db_session, rag_settings, monkeypatch, query)
    retriever.bind_intent(QueryIntent(intent="glossario", confianca=1.0))

    nodes = retriever.retrieve("o que significa cagr")

    assert [node.node.metadata["marcador"] for node in nodes] == ["glossario"]


def test_resolved_municipality_is_not_dropped() -> None:
    """A named municipality stays in every attempt."""
    attempts = filter_attempts([10], [2], glossary=False)
    assert attempts == [([10], [2]), ([10], [])]
    assert ([], []) not in attempts


def test_resolved_municipality_does_not_return_another_city(
    db_session: Session,
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A question about Belo Horizonte does not cite an Uberlândia document."""
    belo = Municipio(id=3106200, nome="Belo Horizonte", estado="MG")
    uber = Municipio(id=3170206, nome="Uberlândia", estado="MG")
    soja = Cultura(slug="soja", nome_display="Soja (em grão)")
    db_session.add_all([belo, uber, soja])
    db_session.flush()
    query = _unit(0)
    db_session.add(
        DocumentoRag(
            municipio_id=uber.id,
            cultura_id=soja.id,
            doc_tipo="par",
            chave=f"par:{uber.id}:{soja.id}",
            conteudo="producao de soja em Uberlandia",
            metadata_={"marcador": "uber"},
            embedding=query,
        )
    )
    db_session.commit()
    retriever = _retriever(db_session, rag_settings, monkeypatch, query)

    nodes = retriever.retrieve("producao de soja em Belo Horizonte")

    assert nodes == []
