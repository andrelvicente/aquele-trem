---
name: data-loading
description: >-
  Load IBGE PAM without corrupting measures. Use when changing ETL, sentinels,
  Parquet, db loaders, crop slugs, or a data migration.
---

# Data loading

Read `etl-patterns.mdc` and `database-patterns.mdc`. Open only the `ARQ` you are closing in `docs/architecture-review/review-v1.md` (ARQ-001, ARQ-002, ARQ-011).

1. Write the test that fails on today's loader before changing it.
2. `"-"` becomes `0.0`. `".."` and `"..."` become `None`. A sentinel cell reads back as SQL `NULL`.
3. A second load updates measures (`on_conflict_do_update`). Assert the new number, not only the row count.
4. Lock `set(etl slugs) == set(db slugs)` with a test.
5. Duplicate natural keys fail before `write_parquet`.
6. Pytest uses the database `aquele_trem_test`. Do not point `tests/db` at the development `DATABASE_URL`: the fixture truncates analytical tables.
