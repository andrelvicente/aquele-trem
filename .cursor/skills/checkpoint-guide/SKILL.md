---
name: checkpoint-guide
description: >-
  Checkpoint status and the CP9 definition of done. Use when the user asks
  what a CP requires, whether a checkpoint is open, or how to close CP9.
---

# Checkpoints

CP0–CP6 and CP8 are done. There is no CP7. CP9 is open. Closed definitions live in `README.md`. Do not re-open a closed checkpoint unless the user names an `ARQ`.

Sentinel target is `None`. `".."` and `"..."` stay `None` through Parquet and PostgreSQL.

## Contracts already locked

| Contract | Value |
|----------|-------|
| Production rows | 259272 |
| Crops | 6 |
| Municipalities | 1662 |
| Years | 2000–2025 |
| Split | train `ano <= 2019`, test `ano >= 2020` |
| CP5 features | 11 |

## CP9

The system runs from zero: compose, `alembic upgrade head`, ETL, loaders, Streamlit, with reproducible versions. That work is the docs and lockfile rows in `architecture-checkin`.

Order: CP0 → CP1 → CP2 → CP3 → CP4 and CP5 → CP6 → CP8 → CP9.
