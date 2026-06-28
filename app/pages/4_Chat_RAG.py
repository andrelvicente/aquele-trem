"""RAG chat page: natural-language queries over agricultural data."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from app.database import get_cached_engine
from db.session import get_session
from rag.config import get_rag_settings
from rag.query.engine import RAGQueryEngine, RAGResponse

st.set_page_config(page_title="Chat RAG — Aquele Trem", layout="wide")
st.title("Chat RAG")
st.caption("Faça perguntas em linguagem natural sobre produção, clusters e previsões.")


@dataclass(frozen=True)
class ChatMessage:
    """Stored chat exchange."""

    role: str
    content: str
    sources: tuple[str, ...] = ()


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


def _ask_rag(question: str) -> RAGResponse:
    """Run a RAG query against the database."""
    with get_session(get_cached_engine()) as session:
        engine = RAGQueryEngine(session)
        return engine.ask(question)


if "rag_messages" not in st.session_state:
    st.session_state.rag_messages: list[ChatMessage] = []

configured, provider_label = _rag_configured()
st.sidebar.header("Configuração")
st.sidebar.write(f"Provedor: **{provider_label}**")

if not configured:
    st.warning(
        "Chat indisponível: configure a chave de API do LLM no `.env` "
        "(OPENAI_API_KEY ou GEMINI_API_KEY) e reinicie o app."
    )

for message in st.session_state.rag_messages:
    with st.chat_message(message.role):
        st.markdown(message.content)
        if message.sources:
            with st.expander("Fontes"):
                for source in message.sources:
                    st.caption(source)

prompt = st.chat_input("Pergunte sobre municípios, culturas ou clusters...")
if prompt:
    if not configured:
        st.error("Configure a chave de API antes de enviar perguntas.")
        st.stop()

    st.session_state.rag_messages.append(ChatMessage(role="user", content=prompt))
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Consultando documentos..."):
            try:
                response = _ask_rag(prompt)
            except Exception as exc:
                st.error(f"Erro ao processar a pergunta: {exc}")
                st.stop()

        st.markdown(response.answer)
        sources = _format_sources(response)
        if sources:
            with st.expander("Fontes"):
                for source in sources:
                    st.caption(source)

    st.session_state.rag_messages.append(
        ChatMessage(role="assistant", content=response.answer, sources=sources)
    )

if st.sidebar.button("Limpar conversa"):
    st.session_state.rag_messages = []
    st.rerun()
