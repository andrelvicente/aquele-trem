---
name: architecture-checkin
description: >-
  Run one architecture theme per session. Use before adapting the project,
  closing an ARQ finding, refactoring, or planning work from the architecture review.
---

# Architecture check-in

North: `docs/architecture-review/review-v1.md`. Read only the `ARQ` section you are closing. Do not copy findings into the reply.

## Session

1. One theme. Test first. Do not start the next theme in the same turn.
2. Say the id, the branch, the commit message, and the acceptance line.
3. Open the layer rule and the layer skill.
4. Refuse climate, NASA, other data sources, edits under `poc/`, overwrites of `docs/**/results-v*/`, and commits of Parquet, `*.joblib`, or `data/` (the tracked CSV stays).
5. A formula, threshold, or evaluation change writes its ADR in the same change. A pipeline re-run copies the current `results-v*` first.

## Before the diff

Failing test first. Keep session, files, and Streamlit out of the function that holds the rule. Update the layer rule in the same change when the practice changes.

Pytest uses the owner URL against `aquele_trem_test`. The fixture truncates analytical tables. `DATABASE_URL_APP` cannot write those tables.

## Exit

`ruff check .`, `ruff format --check .`, `mypy` on the touched packages, `pytest -q`. Record PostgreSQL skips. Skip is not an integration success.

In the review, set that id to `fechado` only with the proving test or command. Do not commit unless the user asks.

## Queue

The CP9 batch on `feature/cp9-architecture` is closed. Do not reopen it. ARQ-013 and ARQ-021 stay written limitations. Optional leftovers are the list "Opcionais / pós-TCC" in the review. One of those is a future theme, not a queue to drain.
