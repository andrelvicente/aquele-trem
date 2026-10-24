---
name: architecture-checkin
description: >-
  Run one CP9 architecture fix per session. Use before adapting the project,
  closing an ARQ finding, refactoring, or planning work from the architecture review.
---

# Architecture check-in

North: `docs/architecture-review/review-v1.md`. Read only the `ARQ` section you are closing. Do not copy findings into the reply.

## Session

1. Pick the first open row below. Do not start the next branch in the same turn.
2. Say the id, the branch, the commit message, and the acceptance line.
3. Open the layer rule and the layer skill named on that row.
4. Refuse climate, NASA, other data sources, edits under `poc/`, overwrites of `docs/**/results-v*/`, and commits of Parquet or `data/` (the tracked CSV stays).
5. A formula, threshold, or evaluation change writes its ADR in the same change. A pipeline re-run copies the current `results-v*` first. These branches do not re-run clustering or prediction.

## Before the diff

Failing test first. Keep session, files, and Streamlit out of the function that holds the rule. If the practice does not fit the layer rule yet, update that rule in the same change and keep `Estado atual: ARQ-xxx` until the code complies.

Do not run database tests against the development `DATABASE_URL` without warning. `tests/db_support.py` truncates analytical tables.

## Exit

`ruff check .`, `ruff format --check .`, `mypy` on the touched packages, `pytest -q`. Record PostgreSQL skips. Skip is not an integration success.

In the review, set that id to `em PR` or `fechado`. `fechado` needs the proving test or command. Delete the rule's `Estado atual` line only after the code complies. Name the next open row. Do not commit unless the user asks.

## Queue

One theme per branch. Acceptance is the whole row.

| Branch | Commit | Acceptance | Open |
|--------|--------|------------|------|
| `feature/cp9-pam-nulls` | `fix(db): persist IBGE missing sentinels as NULL` | `".."` reloads as SQL `NULL`; current counts stay | ARQ-001. Skills: `data-loading`, `ibge-sidra-etl` |
| `feature/cp9-pam-upsert` | `fix(db): refresh PAM measures on reload` | A second load writes the new number | ARQ-002. Skill: `data-loading` |
| `feature/cp9-cluster-run-order` | `fix(app): select latest clustering run by row id` | Two non-lexicographic UUIDs; query returns the greater `id` | ARQ-008. Rule: `app-patterns.mdc` |
| `feature/cp9-rag-grounding` | `fix(rag): keep entity filters and verify vector answers`; `fix(app): hide raw chat exceptions`; `refact(rag): stop importing UI column map` | Resolved municipality does not fall through to the full corpus; a new number in the vector narrative is rejected; the user-facing string does not contain the exception | ARQ-003, ARQ-004, ARQ-009. Skill: `rag-guardrails` |
| `feature/cp9-ml-eval-protocol` | `fix(ml): make Ridge CV year-ordered`; `fix(ml): select reported model on the validation window` | Every validation year is after that fold's training years; `best_model` does not read 2020–2025 RMSE | ARQ-005, ARQ-006. ADR 011. Skill: `ml-evaluation`. No re-run |
| `feature/cp9-multistep-alignment` | `fix(ml): score chained forecast on the one-step row set` | The ratio uses only the intersection of the two samples | ARQ-007. Skill: `ml-evaluation`. No re-run |
| `feature/cp9-repro-docs` | `docs: align checkpoint status, quickstart and feature count` | README from-zero path (compose, `alembic upgrade head`, ETL, loaders, Streamlit; `DATABASE_URL` tracks `POSTGRES_PORT`), `docs/index.md`, ADR 004 says 11 features, tracked CSV stated | ARQ-016, ARQ-017, ARQ-018. Skill: `research-docs`. Rules stay out of this branch |
| `feature/cp9-lockfile` | `chore: pin dependencies with a lockfile` | CI installs from the lock. Polars stays declared. Drop the LlamaIndex vector-store package only if no import remains | ARQ-015 |

The operating layer in this skill, the rules, and `AGENTS.md` is already the agent-practices pass. Change a rule only when it contradicts the code, and keep `Estado atual` until the code matches.

## After the queue

Still one branch each, after the table above is closed:

| Branch | Commit | Acceptance |
|--------|--------|------------|
| `feature/cp9-crop-slug` | `fix(ml): resolve coffee diagnostics by slug` | Diagnostics follow the slug, not ids 2, 3, 4 (ARQ-010) |
| `feature/cp9-slug-contract` | `test(etl): lock crop slugs shared by etl and db` | The two slug sets are equal (ARQ-011) |
| `feature/cp9-ffill-regression` | `test(ml): fail when forward-fill is removed` | 2005 is null, 2003 is 120, the 2006 lag is 120; a future-only value does not fill the past (ARQ-012) |
| `feature/cp9-cache-ttl` | `fix(app): expire cached frames and key GeoJSON by run` | Frames declare `ttl`; enriched GeoJSON is cached by `(cultura, algoritmo, run_id)` (ARQ-022) |

## Leave for after the thesis

ARQ-013 stays a written limitation (in-sample silhouette). The read-only database role (ARQ-014), estimator persistence (ARQ-019), an IBGE municipality code (ARQ-021), strict mypy, and coverage stay out of these branches. ARQ-023: keep the type `refact`; do not rewrite published commits.
