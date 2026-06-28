"""LlamaIndex query engine with cited responses."""

from __future__ import annotations

import logging

from llama_index.core.prompts import PromptTemplate
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.response_synthesizers import get_response_synthesizer
from llama_index.core.schema import NodeWithScore
from llama_index.llms.gemini import Gemini
from llama_index.llms.openai import OpenAI
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from rag.config import LLMProvider, RagSettings, get_rag_settings
from rag.constants import QA_PROMPT_TEMPLATE
from rag.query.retriever import DocumentoRagRetriever
from rag.store.embedder import build_embedder

logger = logging.getLogger(__name__)


class SourceCitation(BaseModel):
    """Traceable source reference for a RAG answer."""

    municipio: str
    estado: str
    cultura: str
    excerpt: str
    documento_id: int | None = None


class RAGResponse(BaseModel):
    """Structured RAG answer with source citations."""

    answer: str
    sources: list[SourceCitation] = Field(default_factory=list)


def build_llm(settings: RagSettings):
    """Instantiate the configured generation LLM."""
    provider: LLMProvider = settings.llm_provider
    model = settings.resolved_llm_model

    if provider == "openai":
        if not settings.openai_api_key:
            msg = "OPENAI_API_KEY is required when LLM_PROVIDER=openai"
            raise ValueError(msg)
        return OpenAI(model=model, api_key=settings.openai_api_key)

    if provider == "gemini":
        if not settings.gemini_api_key:
            msg = "GEMINI_API_KEY is required when LLM_PROVIDER=gemini"
            raise ValueError(msg)
        return Gemini(model=model, api_key=settings.gemini_api_key)

    msg = f"Unsupported LLM provider: {provider}"
    raise ValueError(msg)


def _extract_citations(source_nodes: list[NodeWithScore]) -> list[SourceCitation]:
    """Build citation objects from retrieved source nodes."""
    citations: list[SourceCitation] = []
    for item in source_nodes:
        metadata = item.node.metadata or {}
        excerpt = item.node.get_content()[:240]
        citations.append(
            SourceCitation(
                municipio=str(metadata.get("municipio", "desconhecido")),
                estado=str(metadata.get("estado", "MG")),
                cultura=str(metadata.get("cultura", "desconhecida")),
                excerpt=excerpt,
                documento_id=(
                    int(metadata["documento_id"])
                    if metadata.get("documento_id") is not None
                    else None
                ),
            )
        )
    return citations


class RAGQueryEngine:
    """High-level RAG interface: question in, cited answer out."""

    def __init__(
        self,
        session: Session,
        *,
        settings: RagSettings | None = None,
    ) -> None:
        """Build LlamaIndex query engine components."""
        self._session = session
        self._settings = settings or get_rag_settings()
        self._llm = build_llm(self._settings)
        self._embed_model = build_embedder(self._settings)

        retriever = DocumentoRagRetriever(
            session,
            settings=self._settings,
            similarity_top_k=self._settings.rag_top_k,
        )
        response_synthesizer = get_response_synthesizer(
            llm=self._llm,
            text_qa_template=PromptTemplate(QA_PROMPT_TEMPLATE),
        )
        self._query_engine = RetrieverQueryEngine(
            retriever=retriever,
            response_synthesizer=response_synthesizer,
        )

    def ask(self, question: str) -> RAGResponse:
        """Answer a natural-language question with traceable citations."""
        logger.info("RAG query: %s", question)
        response = self._query_engine.query(question)
        sources = _extract_citations(list(response.source_nodes))
        return RAGResponse(answer=str(response), sources=sources)
