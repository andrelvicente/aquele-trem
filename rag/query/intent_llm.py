"""Optional LLM fallback for low-confidence intents. Tests leave it unused."""

from __future__ import annotations

import json
import logging
import re

from llama_index.llms.openai import OpenAI

from rag.config import RagSettings
from rag.query.intent import IntentCatalog, IntentName, QueryIntent

logger = logging.getLogger(__name__)

CONFIDENCE_FLOOR = 0.6
_INTENTS: tuple[IntentName, ...] = (
    "valor_pontual",
    "serie",
    "variacao",
    "ranking",
    "comparacao_municipios",
    "comparacao_culturas",
    "total_estado",
    "participacao",
    "cluster",
    "previsao",
    "cobertura",
    "glossario",
    "fora_escopo",
    "desconhecida",
)


def refine_intent(
    question: str,
    intent: QueryIntent,
    catalog: IntentCatalog,
    settings: RagSettings,
) -> QueryIntent:
    """Replace only the intent name when confidence is low.

    Municipality ids and crop slugs stay as the deterministic parser resolved them.
    Any failure keeps that parser result.
    """
    del catalog
    if intent.confianca >= CONFIDENCE_FLOOR or not settings.openai_api_key:
        return intent
    if settings.llm_provider != "openai":
        return intent
    prompt = (
        "Classifique a pergunta em exatamente um destes rótulos: "
        + ", ".join(_INTENTS)
        + '. Responda só JSON {"intent": "<rótulo>"}.\nPergunta: '
        + question
    )
    try:
        llm = OpenAI(
            model=settings.resolved_llm_model,
            api_key=settings.openai_api_key,
            temperature=0,
        )
        match = re.search(r"\{.*\}", str(llm.complete(prompt)), flags=re.DOTALL)
        if match is None:
            return intent
        payload = json.loads(match.group(0))
        name = payload.get("intent")
    except Exception:
        logger.exception("Intent fallback failed; keeping the deterministic parse")
        return intent
    if name not in _INTENTS:
        return intent
    return intent.model_copy(update={"intent": name, "confianca": CONFIDENCE_FLOOR})
