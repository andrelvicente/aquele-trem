# AGENTS.md — Aquele Trem

Agricultural analytics TCC. Hard boundaries are in the always-on rules. This file is only the index.

Open one layer skill before a diff. One `ARQ` per session (`architecture-checkin`).

| Work | Rule | Skill |
|------|------|-------|
| Any adaptation | `architecture-north.mdc` | `architecture-checkin` |
| ETL or loaders | `etl-patterns.mdc`, `database-patterns.mdc` | `data-loading`, `ibge-sidra-etl` |
| Prediction or clustering | `ml-patterns.mdc` | `ml-evaluation`, `research-docs` |
| RAG or the chat page | `rag-patterns.mdc`, `app-patterns.mdc` | `rag-guardrails` |
| Thesis docs | `docs-conventions.mdc` | `research-docs` |
| Checkpoint status | `project-context.mdc` | `checkpoint-guide` |

UI is Streamlit. `frontend-standards.mdc` only blocks a `frontend/` package that does not exist.

Python: 3.12, `pathlib.Path`, `logging`, ruff, mypy as configured (not strict). `RANDOM_STATE = 42`. No `print` in production code.
