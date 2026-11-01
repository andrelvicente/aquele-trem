"""Narrate a ToolResult without adding numbers. Temperature is 0."""

from __future__ import annotations

import logging

from llama_index.llms.openai import OpenAI

from rag.config import RagSettings

logger = logging.getLogger(__name__)

SYNTH_PROMPT = (
    "Você narra dados agrícolas de Minas Gerais em português.\n"
    "Use exatamente os números da seção FATOS. Não calcule, não arredonde, não invente.\n"
    "Cite município, cultura, período e unidade quando aparecerem em FATOS.\n"
    "Se FATOS disser que não há número, diga isso e pare.\n"
    "Se FATOS trouxer números, nunca diga que não há número: descreva-os. "
    "Se FATOS citar um ano ou um período, os números são desse recorte. "
    "Não diga que o ano pedido está ausente quando ele aparece em FATOS.\n"
    "Se a pergunta pedir um cálculo que FATOS não traz, apresente os valores de FATOS "
    "e diga que a diferença não foi calculada.\n"
    "Se FATOS listar municípios de um cluster, esses municípios são a resposta. "
    "Não diga que falta informação sobre outros municípios.\n\n"
    "FATOS:\n{fatos}\n\n"
    "CONTEXTO:\n{contexto}\n\n"
    "Pergunta: {pergunta}\n"
    "Resposta:"
)


def synthesize(
    question: str,
    fatos: str,
    *,
    settings: RagSettings,
    contexto: str = "",
) -> str | None:
    """Return a narrative, or None when no LLM key is configured."""
    if settings.llm_provider != "openai" or not settings.openai_api_key:
        return None
    llm = OpenAI(
        model=settings.resolved_llm_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )
    try:
        response = llm.complete(
            SYNTH_PROMPT.format(
                fatos=fatos,
                contexto=contexto or "(nenhum)",
                pergunta=question,
            )
        )
    except Exception:
        logger.exception("Synthesis failed; the deterministic answer will be kept")
        return None
    text = str(response).strip()
    return text or None
