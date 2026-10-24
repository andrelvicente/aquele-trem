"""User-facing failure text. Diagnostics stay in the log."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

CHAT_FAILURE = "Não foi possível responder agora."


def chat_failure_message() -> str:
    """Log the active exception and return a fixed sentence."""
    logger.exception("RAG query failed")
    return CHAT_FAILURE
