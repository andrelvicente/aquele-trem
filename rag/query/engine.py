"""LlamaIndex query engine with cited responses."""

from __future__ import annotations

import json
import logging
import time
from typing import Literal

from llama_index.core.llms import LLM
from llama_index.core.prompts import PromptTemplate
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.response_synthesizers import get_response_synthesizer
from llama_index.core.schema import NodeWithScore
from llama_index.llms.gemini import Gemini
from llama_index.llms.openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from db.models import Municipio
from rag.answer.render import render_answer
from rag.answer.synth import synthesize
from rag.answer.verify import grounded_narrative, verify_numbers
from rag.config import LLMProvider, RagSettings, get_rag_settings
from rag.constants import QA_PROMPT_TEMPLATE
from rag.query.entities import PREFERRED_STATE, MunicipioRef, normalize_text
from rag.query.intent import IntentCatalog, QueryIntent, parse_intent
from rag.query.intent_llm import refine_intent
from rag.query.retriever import DocumentoRagRetriever
from rag.query.router import execute, route
from rag.tools.result import ToolResult

logger = logging.getLogger(__name__)


class SourceCitation(BaseModel):
    """Traceable source reference for a RAG answer."""

    municipio: str
    estado: str
    cultura: str
    excerpt: str
    documento_id: int | None = None


class RAGResponse(BaseModel):
    """Structured RAG answer with source citations and, when used, tool facts."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    answer: str
    sources: list[SourceCitation] = Field(default_factory=list)
    intent: QueryIntent | None = None
    facts: ToolResult | None = None
    modo: Literal["ferramenta", "vetorial", "recusa", "esclarecimento"] = "vetorial"
    sugestoes: tuple[str, ...] = ()
    log_id: int | None = None


def build_llm(settings: RagSettings) -> LLM:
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


def _load_catalog(session: Session) -> IntentCatalog:
    """MG municipalities for resolution, plus names that exist only outside MG."""
    rows = list(session.scalars(select(Municipio)).all())
    mg_rows = [row for row in rows if row.estado == PREFERRED_STATE]
    mg_names = {normalize_text(row.nome) for row in mg_rows}
    municipios = tuple(MunicipioRef(id=row.id, nome=row.nome, estado=row.estado) for row in mg_rows)
    fora = tuple(
        sorted(
            {
                row.nome
                for row in rows
                if row.estado != PREFERRED_STATE and normalize_text(row.nome) not in mg_names
            }
        )
    )
    return IntentCatalog(municipios=municipios, nomes_fora_mg=fora)


def _citation_from_facts(result: ToolResult) -> SourceCitation:
    """Cite the tool row instead of a retrieved document."""
    row = result.linhas[0] if result.linhas else {}
    municipio = row.get("municipio", "Minas Gerais")
    cultura = row.get("cultura", result.proveniencia.get("variavel", "PAM"))
    return SourceCitation(
        municipio=str(municipio),
        estado="MG",
        cultura=str(cultura),
        excerpt=f"{result.ferramenta} · {result.unidade}",
    )


class RAGQueryEngine:
    """High-level RAG interface: question in, cited answer out."""

    def __init__(
        self,
        session: Session,
        *,
        settings: RagSettings | None = None,
    ) -> None:
        """Bind the session. The LLM is created only when a vector answer is needed."""
        self._session = session
        self._settings = settings or get_rag_settings()
        self._retriever: DocumentoRagRetriever | None = None
        self._query_engine: RetrieverQueryEngine | None = None

    def _catalog(self) -> IntentCatalog:
        return _load_catalog(self._session)

    def _vector_engine(self) -> RetrieverQueryEngine:
        if self._query_engine is None:
            llm = build_llm(self._settings)
            self._retriever = DocumentoRagRetriever(
                self._session,
                settings=self._settings,
                similarity_top_k=self._settings.rag_top_k,
            )
            response_synthesizer = get_response_synthesizer(
                llm=llm,
                text_qa_template=PromptTemplate(QA_PROMPT_TEMPLATE),
            )
            self._query_engine = RetrieverQueryEngine(
                retriever=self._retriever,
                response_synthesizer=response_synthesizer,
            )
        return self._query_engine

    def ask(
        self,
        question: str,
        *,
        previous_intent: QueryIntent | None = None,
    ) -> RAGResponse:
        """Answer a question from a SQL tool, or from documents when no tool applies."""
        logger.info("RAG query: %s", question)
        started = time.perf_counter()
        catalog = self._catalog()
        intent = refine_intent(
            question,
            parse_intent(question, catalog, previous=previous_intent),
            catalog,
            self._settings,
        )
        chosen = route(intent)
        if chosen.modo in {"recusa", "esclarecimento"}:
            log_id = self._log(
                question,
                intent,
                ferramenta=None,
                modo=chosen.modo,
                latencia_ms=int((time.perf_counter() - started) * 1000),
                verificado=None,
            )
            return RAGResponse(
                answer=chosen.mensagem or "",
                intent=intent,
                modo=chosen.modo,
                sugestoes=chosen.sugestoes,
                log_id=log_id,
            )
        if chosen.modo == "ferramenta":
            result = execute(self._session, intent, chosen)
            if result is None:
                return RAGResponse(
                    answer="Não foi possível consultar esse número.",
                    intent=intent,
                    modo="esclarecimento",
                    sugestoes=chosen.sugestoes,
                )
            answer = render_answer(intent, result)
            narrative = synthesize(question, answer, settings=self._settings)
            if narrative:
                allowed = tuple(
                    str(row["municipio"]) for row in result.linhas if row.get("municipio")
                )
                check = verify_numbers(
                    narrative,
                    answer,
                    allowed_names=allowed,
                    catalog_names=tuple(item.nome for item in catalog.municipios),
                )
                if check.ok:
                    answer = narrative
                else:
                    answer = f"{answer}\n\n_narrativa omitida por inconsistência numérica_"
            sources = [_citation_from_facts(result)] if result.linhas else []
            log_id = self._log(
                question,
                intent,
                ferramenta=result.ferramenta,
                modo="ferramenta",
                latencia_ms=int((time.perf_counter() - started) * 1000),
                verificado=narrative is None or narrative == answer,
            )
            return RAGResponse(
                answer=answer,
                sources=sources,
                intent=intent,
                facts=result,
                modo="ferramenta",
                log_id=log_id,
            )
        try:
            engine = self._vector_engine()
            if self._retriever is not None:
                self._retriever.bind_intent(intent)
            response = engine.query(question)
        except ValueError:
            logger.info("Vector answer skipped: LLM key is not configured")
            return RAGResponse(
                answer=(
                    "A busca nos documentos precisa de uma chave de LLM. "
                    "Perguntas com número — produção, ranking, total, comparação — "
                    "continuam disponíveis."
                ),
                intent=intent,
                modo="vetorial",
            )
        sources = _extract_citations(list(response.source_nodes))
        reference = "\n".join(item.node.get_content() for item in response.source_nodes)
        allowed = tuple(source.municipio for source in sources if source.municipio)
        narrative, verified = grounded_narrative(
            str(response),
            reference,
            allowed_names=allowed,
            catalog_names=tuple(item.nome for item in catalog.municipios),
        )
        log_id = self._log(
            question,
            intent,
            ferramenta=None,
            modo="vetorial",
            latencia_ms=int((time.perf_counter() - started) * 1000),
            verificado=verified,
        )
        return RAGResponse(
            answer=narrative,
            sources=sources,
            intent=intent,
            modo="vetorial",
            log_id=log_id,
        )

    def _log(
        self,
        question: str,
        intent: QueryIntent,
        *,
        ferramenta: str | None,
        modo: str,
        latencia_ms: int,
        verificado: bool | None,
    ) -> int | None:
        """Persist one question. Failures never change the answer."""
        try:
            row = self._session.execute(
                text(
                    "INSERT INTO rag_query_log "
                    "(pergunta, intent, ferramenta, modo, latencia_ms, verificado) "
                    "VALUES (:pergunta, CAST(:intent AS jsonb), :ferramenta, :modo, "
                    ":latencia_ms, :verificado) RETURNING id"
                ),
                {
                    "pergunta": question,
                    "intent": json.dumps(intent.model_dump(), ensure_ascii=False),
                    "ferramenta": ferramenta,
                    "modo": modo,
                    "latencia_ms": latencia_ms,
                    "verificado": verificado,
                },
            ).first()
        except Exception:
            logger.debug("rag_query_log insert skipped", exc_info=True)
            return None
        if row is None:
            return None
        try:
            return int(row[0])
        except (TypeError, ValueError):
            return None
