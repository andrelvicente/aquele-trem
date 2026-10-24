---
name: rag-guardrails
description: >-
  Keep RAG answers grounded and the chat safe. Use when changing rag/query,
  retriever, tools, golden SQL, numeric verification, or app/pages/4_Chat_RAG.py.
---

# RAG guardrails

Read `rag-patterns.mdc` and `app-patterns.mdc`. Open only the `ARQ` you are closing (ARQ-003, ARQ-004, ARQ-009, ARQ-014).

1. If the question resolved a municipality, retrieval does not fall through to the unfiltered corpus.
2. Vector text passes `verify_numbers` before the user sees it. A new number or a new municipality drops the narrative.
3. Tool answers stay on the allowlist. The LLM does not write SQL. Bind parameters in production SQL and in golden SQL.
4. `app` may import `rag`. `rag` may import `db`. `rag` does not import `app`.
5. The chat shows a fixed Portuguese sentence on failure and calls `logger.exception`. Do not interpolate the exception.
6. Cite the tool row, or the document id plus municipality, crop, and an excerpt.
7. A read-only database role is post-thesis. Do not add it in the grounding change.
