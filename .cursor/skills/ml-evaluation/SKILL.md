---
name: ml-evaluation
description: >-
  Keep prediction and clustering evaluation honest. Use when changing the
  temporal split, metrics, best_model, Ridge CV, multi-step forecast, K
  selection, or feature formulas.
---

# ML evaluation

Read `ml-patterns.mdc` and, if the change is a formula or a re-run, `research-docs`. Open only the `ARQ` you are closing (ARQ-010, ARQ-012, ARQ-013).

1. Write a unit test that needs no PostgreSQL and fails on today's behavior.
2. Every Ridge validation year is after that fold's training years. Sorting by `municipio_id` is not a time split.
3. The reported model is chosen on 2018–2019, not on 2020–2025 RMSE.
4. Multi-step RMSE and one-step RMSE share the same row index. Test-window area and yield lags stay at the last train year.
5. Crops resolve by slug. `FEATURE_COLUMNS` has 11 names.
6. The forward-fill test fails if `ffill` is removed. A future-only value does not fill the past.
7. Clustering silhouette is in-sample. Say so. Do not add a holdout unless the user asks.
8. A formula, threshold, or protocol change needs an ADR. Archive `docs/**/results-v*/` before any re-run. Do not re-run CP4 or CP5 to refresh archived numbers.
9. Read `docs/cp5-prediction/results-v5/report.json` before citing a metric. Do not invent one.
