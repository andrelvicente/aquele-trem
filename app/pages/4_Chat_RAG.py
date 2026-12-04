"""RAG chat page: natural-language queries over agricultural data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import streamlit as st

from app.database import get_cached_engine
from app.errors import chat_failure_message
from db.session import get_session
from rag.config import get_rag_settings
from rag.query.engine import RAGQueryEngine, RAGResponse
from rag.query.intent import QueryIntent

st.set_page_config(page_title="Chat RAG — Aquele Trem", layout="wide")
st.title("Chat RAG")
st.caption("Faça perguntas em linguagem natural sobre produção, clusters e previsões.")


@dataclass(frozen=True)
class ChatMessage:
    """Stored chat exchange."""

    role: str
    content: str
    sources: tuple[str, ...] = ()
    intent: dict[str, Any] | None = None
    facts: tuple[dict[str, object], ...] | None = None
    modo: str | None = None
    sugestoes: tuple[str, ...] = ()
    log_id: int | None = None


def _rag_configured() -> tuple[bool, str]:
    """Check whether the configured LLM provider has an API key."""
    settings = get_rag_settings()
    if settings.llm_provider == "openai":
        if settings.openai_api_key:
            return True, f"OpenAI ({settings.resolved_llm_model})"
        return False, "Defina OPENAI_API_KEY no arquivo .env"
    if settings.gemini_api_key:
        return True, f"Gemini ({settings.resolved_llm_model})"
    return False, "Defina GEMINI_API_KEY no arquivo .env"


def _format_sources(response: RAGResponse) -> tuple[str, ...]:
    """Convert source citations to compact display strings."""
    formatted: list[str] = []
    for source in response.sources:
        formatted.append(
            f"{source.municipio}/{source.estado} — {source.cultura}: {source.excerpt[:180]}..."
        )
    return tuple(formatted)


def _facts_rows(response: RAGResponse) -> tuple[dict[str, object], ...] | None:
    """Project tool rows onto the declared columns. Internal ids stay out of the table."""
    if response.facts is None or not response.facts.linhas:
        return None
    columns = response.facts.colunas
    return tuple({column: row.get(column) for column in columns} for row in response.facts.linhas)


def _previous_intent() -> QueryIntent | None:
    raw = st.session_state.get("rag_last_intent")
    if not isinstance(raw, dict):
        return None
    return QueryIntent.model_validate(raw)


def _ask_rag(question: str) -> RAGResponse:
    """Run a RAG query against the database, inheriting slots from the last turn."""
    with get_session(get_cached_engine()) as session:
        engine = RAGQueryEngine(session)
        return engine.ask(question, previous_intent=_previous_intent())


def _period(intent: dict[str, Any]) -> str:
    ano = intent.get("ano")
    inicio = intent.get("ano_inicio")
    fim = intent.get("ano_fim")
    if isinstance(inicio, int) and isinstance(fim, int):
        return f"{inicio}–{fim}"
    if isinstance(ano, int):
        return str(ano)
    return "—"


def _suggestion_prompt(suggestion: str, intent: dict[str, Any] | None) -> str:
    """Turn a button label into the next question."""
    if "?" in suggestion:
        return suggestion
    culturas = (intent or {}).get("cultura_slugs") or ["soja"]
    cultura = culturas[0] if isinstance(culturas, list) and culturas else "soja"
    ano = (intent or {}).get("ano")
    ano_txt = f" em {ano}" if isinstance(ano, int) else ""
    return f"produção de {cultura} em {suggestion}{ano_txt}"


def _set_feedback(log_id: int, value: int) -> None:
    """Store a thumbs value on the question log. No personal data."""
    from sqlalchemy import text

    with get_session(get_cached_engine()) as session:
        session.execute(
            text("UPDATE rag_query_log SET feedback = :value WHERE id = :log_id"),
            {"value": value, "log_id": log_id},
        )


def _remember(response: RAGResponse) -> None:
    if response.intent is None or response.modo == "recusa":
        return
    st.session_state.rag_last_intent = response.intent.model_dump(mode="json")


if "rag_messages" not in st.session_state:
    st.session_state.rag_messages = []

configured, provider_label = _rag_configured()
st.sidebar.header("Configuração")
st.sidebar.write(f"Provedor: **{provider_label}**")
if configured:
    st.sidebar.caption("Números vêm das ferramentas SQL. O LLM só narra documentos.")
else:
    st.sidebar.warning(
        "Sem chave de LLM: produção, ranking, totais e comparações respondem pelo banco. "
        "Glossário e perfil narrativo ficam desligados."
    )

for index, message in enumerate(st.session_state.rag_messages):
    with st.chat_message(message.role):
        st.markdown(message.content)
        if message.facts and len(message.facts) >= 2:
            st.dataframe(list(message.facts), hide_index=True)
        if message.intent:
            with st.expander("Entidades detectadas"):
                raw_culturas = message.intent.get("cultura_slugs")
                culturas = raw_culturas if isinstance(raw_culturas, list) else []
                nomes = sorted(
                    {str(row["municipio"]) for row in (message.facts or ()) if row.get("municipio")}
                )
                st.write(f"Município: {', '.join(nomes) if nomes else '—'}")
                st.write(f"Cultura: {', '.join(str(item) for item in culturas) or '—'}")
                st.write(f"Variável: {message.intent.get('variavel', '—')}")
                st.write(f"Período: {_period(message.intent)}")
        if message.sources:
            with st.expander("Fontes"):
                for source in message.sources:
                    st.caption(source)
        if message.log_id is not None:
            col_up, col_down = st.columns(2)
            if col_up.button("Útil", key=f"up-{message.log_id}"):
                _set_feedback(message.log_id, 1)
            if col_down.button("Não útil", key=f"down-{message.log_id}"):
                _set_feedback(message.log_id, -1)
        for suggestion_index, suggestion in enumerate(message.sugestoes):
            label = suggestion if "?" in suggestion else f"Você quis dizer {suggestion}?"
            if st.button(label, key=f"sug-{index}-{suggestion_index}"):
                st.session_state.rag_pending = _suggestion_prompt(suggestion, message.intent)
                st.rerun()

pending = st.session_state.pop("rag_pending", None)
prompt = pending or st.chat_input("Pergunte sobre municípios, culturas ou clusters...")
if isinstance(prompt, str) and prompt:
    try:
        response = _ask_rag(prompt)
    except Exception:
        st.session_state.rag_messages.append(ChatMessage(role="user", content=prompt))
        st.session_state.rag_messages.append(
            ChatMessage(role="assistant", content=chat_failure_message())
        )
        st.rerun()
    else:
        facts = _facts_rows(response)
        _remember(response)
        st.session_state.rag_messages.append(ChatMessage(role="user", content=prompt))
        st.session_state.rag_messages.append(
            ChatMessage(
                role="assistant",
                content=response.answer,
                sources=_format_sources(response),
                intent=(
                    None if response.intent is None else response.intent.model_dump(mode="json")
                ),
                facts=facts,
                modo=response.modo,
                sugestoes=response.sugestoes,
                log_id=response.log_id,
            )
        )
        st.rerun()

if st.sidebar.button("Limpar conversa"):
    st.session_state.rag_messages = []
    st.session_state.rag_last_intent = None
    st.rerun()
