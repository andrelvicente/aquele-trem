"""Batch embedding via OpenAI."""

from __future__ import annotations

import logging
from collections.abc import Sequence

from llama_index.embeddings.openai import OpenAIEmbedding

from rag.config import RagSettings, get_rag_settings

logger = logging.getLogger(__name__)


def build_embedder(settings: RagSettings | None = None) -> OpenAIEmbedding:
    """Create an OpenAI embedding client from settings."""
    resolved = settings or get_rag_settings()
    if not resolved.openai_api_key:
        msg = "OPENAI_API_KEY is required for embedding generation"
        raise ValueError(msg)
    return OpenAIEmbedding(
        model=resolved.embedding_model,
        api_key=resolved.openai_api_key,
    )


def embed_texts(
    texts: Sequence[str],
    *,
    settings: RagSettings | None = None,
    batch_size: int | None = None,
) -> list[list[float]]:
    """Embed texts in batches and return vectors aligned with input order."""
    if not texts:
        return []

    resolved = settings or get_rag_settings()
    embedder = build_embedder(resolved)
    chunk_size = batch_size or resolved.rag_batch_size

    vectors: list[list[float]] = []
    for start in range(0, len(texts), chunk_size):
        batch = list(texts[start : start + chunk_size])
        batch_vectors = embedder.get_text_embedding_batch(batch, show_progress=False)
        vectors.extend(batch_vectors)
        logger.debug("Embedded batch %d–%d", start + 1, start + len(batch))

    return vectors
