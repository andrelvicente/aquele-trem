"""Tests for RAG query engine."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from llama_index.core.schema import NodeWithScore, TextNode
from sqlalchemy.orm import Session

from rag.config import RagSettings
from rag.documents.generator import GeneratedDocument
from rag.query.engine import RAGQueryEngine, _extract_citations, build_llm
from rag.query.entities import MunicipioRef
from rag.query.intent import IntentCatalog
from rag.store.loader import load_documents
from rag.tools.result import ToolResult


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
        "rag.query.retriever.build_embedder",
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
    response = engine.ask("o que significa coeficiente de variação")

    assert "Belo Horizonte" in response.answer
    assert len(response.sources) == 1
    assert response.sources[0].municipio == "Belo Horizonte"
    assert response.modo == "vetorial"


def _offline_engine(monkeypatch: pytest.MonkeyPatch) -> RAGQueryEngine:
    """Engine whose catalog and tools are in memory, with no LLM key."""
    catalog = IntentCatalog(
        municipios=(MunicipioRef(id=3170206, nome="Uberlândia", estado="MG"),),
    )
    facts = ToolResult(
        ferramenta="get_value",
        colunas=("municipio", "cultura", "ano", "valor"),
        linhas=(
            {
                "municipio": "Uberlândia",
                "cultura": "Soja (em grão)",
                "ano": 2020,
                "valor": 143820.0,
            },
        ),
        unidade="t",
        proveniencia={"tabela": "producao_agricola", "ano": 2020},
        vazio=False,
    )
    monkeypatch.setattr(RAGQueryEngine, "_catalog", lambda self: catalog)
    monkeypatch.setattr("rag.query.engine.execute", lambda session, intent, chosen: facts)

    def _forbid_llm(settings: RagSettings) -> None:
        raise AssertionError("LLM must stay unused")

    monkeypatch.setattr("rag.query.engine.build_llm", _forbid_llm)
    settings = RagSettings(OPENAI_API_KEY="")
    return RAGQueryEngine(MagicMock(spec=Session), settings=settings)


def test_ask_tool_route_without_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """A point question is answered from the tool, without building an LLM."""
    engine = _offline_engine(monkeypatch)
    response = engine.ask("qual a produção de soja em Uberlândia em 2020")

    assert response.modo == "ferramenta"
    assert response.facts is not None
    assert response.facts.linhas[0]["valor"] == 143820.0
    assert "143.820" in response.answer
    assert response.intent is not None
    assert response.intent.cultura_slugs == ("soja",)


def test_ask_inherits_previous_intent(monkeypatch: pytest.MonkeyPatch) -> None:
    """A short follow-up keeps the municipality and crop from the previous turn."""
    engine = _offline_engine(monkeypatch)
    first = engine.ask("produção de soja em Uberlândia em 2020")
    second = engine.ask("e em 2019?", previous_intent=first.intent)

    assert second.modo == "ferramenta"
    assert second.intent is not None
    assert second.intent.ano == 2019
    assert second.intent.municipio_ids == (3170206,)
    assert second.intent.cultura_slugs == ("soja",)


def test_ask_refuses_out_of_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    """Weather questions are refused before any LLM or tool call."""
    engine = _offline_engine(monkeypatch)
    response = engine.ask("vai chover em Uberlândia")

    assert response.modo == "recusa"
    assert response.facts is None
    assert response.sugestoes
    assert "clima" in response.answer
