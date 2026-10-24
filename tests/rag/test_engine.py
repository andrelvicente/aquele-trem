"""Tests for RAG query engine."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from llama_index.core.schema import NodeWithScore, TextNode
from sqlalchemy.orm import Session

from rag.config import RagSettings
from rag.documents.generator import GeneratedDocument
from rag.query.engine import RAGQueryEngine, _extract_citations, build_llm
from rag.store.loader import load_documents


def test_extract_citations_from_source_nodes() -> None:
    """Citation extraction must surface municipio, cultura and excerpt."""
    node = TextNode(
        text="Análise agrícola municipal — Uberlândia (MG), cultura Soja (em grão).",
        metadata={
            "municipio": "Uberlândia",
            "estado": "MG",
            "cultura": "Soja (em grão)",
            "documento_id": 42,
        },
    )
    citations = _extract_citations([NodeWithScore(node=node, score=0.9)])

    assert len(citations) == 1
    assert citations[0].municipio == "Uberlândia"
    assert citations[0].cultura == "Soja (em grão)"
    assert citations[0].documento_id == 42
    assert citations[0].excerpt.startswith("Análise agrícola municipal")


def test_build_llm_openai(rag_settings: RagSettings) -> None:
    """OpenAI provider must instantiate without raising."""
    llm = build_llm(rag_settings)
    assert llm.metadata.model_name == "gpt-4o-mini"


def test_build_llm_gemini(monkeypatch: pytest.MonkeyPatch) -> None:
    """Gemini provider must wire the configured model name."""
    settings = RagSettings(
        LLM_PROVIDER="gemini",
        GEMINI_API_KEY="test-gemini-key",
        LLM_MODEL="gemini-1.5-flash",
    )
    mock_llm = MagicMock()
    mock_llm.metadata.model_name = "gemini-1.5-flash"
    monkeypatch.setattr("rag.query.engine.Gemini", lambda **kwargs: mock_llm)

    llm = build_llm(settings)

    assert llm.metadata.model_name == "gemini-1.5-flash"


def test_ask_returns_cited_response(
    db_session: Session,
    sample_generated_document: GeneratedDocument,
    zero_embedding: list[float],
    rag_settings: RagSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Query engine must return answer text and populated source citations."""
    load_documents(db_session, [sample_generated_document], [zero_embedding])
    db_session.commit()

    class _FakeResponse:
        source_nodes: list[NodeWithScore]

        def __str__(self) -> str:
            return "A produção de soja em Belo Horizonte apresentou tendência positiva."

    mock_response = _FakeResponse()
    mock_response.source_nodes = [
        NodeWithScore(
            node=TextNode(
                text=sample_generated_document.conteudo,
                metadata={
                    **sample_generated_document.metadata,
                    "documento_id": 1,
                },
            ),
            score=0.95,
        )
    ]

    mock_query_engine = MagicMock()
    mock_query_engine.query.return_value = mock_response

    monkeypatch.setattr(
        "rag.query.engine.build_embedder",
        lambda settings=None: MagicMock(get_query_embedding=lambda q: zero_embedding),
    )
    monkeypatch.setattr(
        "rag.query.engine.build_llm",
        lambda settings: MagicMock(),
    )
    monkeypatch.setattr(
        "rag.query.engine.RetrieverQueryEngine",
        lambda **kwargs: mock_query_engine,
    )

    engine = RAGQueryEngine(db_session, settings=rag_settings)
    response = engine.ask("Qual a tendência da soja em Belo Horizonte?")

    assert "Belo Horizonte" in response.answer
    assert len(response.sources) == 1
    assert response.sources[0].municipio == "Belo Horizonte"
