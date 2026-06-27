# AGENTS.md — Aquele Trem

Guidance for AI coding agents working on this repository.

## Project

TCC (undergraduate thesis): agricultural analytics platform for Minas Gerais municipalities. Hybrid model — 60% scientific / 40% system.

**Capabilities:** ETL, clustering, prediction, RAG natural-language queries, web dashboard.

## Data Source (strict boundary)

- **IBGE PAM only** — SIDRA table 5457 (`data/ibge_pam_raw_dataset.csv`)
- Single wide-format CSV unifying temporary and permanent crops (no split between 1612/1613 needed)
- `poc/nasa/` exists but is **out of scope** — never reference NASA, climate, or external APIs
- Region: Minas Gerais (`31xxxxx` IBGE codes)
- Period: 2001–2024
- Crops: soy, corn, sugarcane, coffee

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Data | Pandas, Polars, PostgreSQL |
| ML | Scikit-learn, XGBoost |
| RAG | LlamaIndex, pgvector |
| Backend | FastAPI, SQLAlchemy, Alembic, Pydantic |
| Frontend | React, TypeScript |
| Tooling | ruff, mypy, pre-commit, pytest, ESLint, Prettier |

## Directory Layout

```
aquele-trem/
├── poc/ibge/pam/               # Reference PoC — do not evolve
├── data/
│   ├── ibge_pam_raw_dataset.csv  # Immutable IBGE SIDRA 5457 export (gitignored)
│   └── processed/                # Normalized Parquet (gitignored)
├── etl/              # Extraction and transformation
├── db/               # SQLAlchemy models, Alembic, loaders
├── ml/clustering/    # K-Means, DBSCAN
├── ml/prediction/    # Linear Regression, XGBoost
├── rag/              # LlamaIndex + pgvector
├── api/              # FastAPI (routes → services → repositories)
├── frontend/         # React + TypeScript
├── tests/            # pytest (mirrors source structure)
└── .cursor/
    ├── rules/        # Cursor rules (layer-specific conventions)
    └── skills/       # Cursor skills (checkpoint guide, IBGE ETL)
```

## Coding Conventions

- **Commits:** Conventional Commits — `feat(etl):`, `fix(api):`, `docs:`, etc.
- **Branches:** `feature/cp{N}-{short-description}`
- **Python:** 3.11+, type hints, `pathlib.Path`, `logging`, ruff + mypy
- **Frontend:** functional components, TypeScript strict, no `any`
- **Config:** 12-factor via environment variables
- **Reproducibility:** `RANDOM_STATE = 42` in `ml/constants.py`
- **Data:** `data/ibge_pam_raw_dataset.csv` is immutable; large files stay out of Git

## Checkpoint Progress

| CP | Name | Status |
|----|------|--------|
| CP0 | Foundation | pending |
| CP1 | ETL | pending |
| CP2 | Database | pending |
| CP3 | Feature Engineering | pending |
| CP4 | Clustering | pending |
| CP5 | Prediction | pending |
| CP6 | RAG | pending |
| CP7 | API | pending |
| CP8 | Frontend | pending |
| CP9 | Integration | pending |

Each CP closes only when its DoD is met. See `README.md` for full definitions.

## What to Avoid

- Do not modify or evolve `poc/ibge/pam/` — reference only
- Do not reference `poc/nasa/` or integrate climate/external data
- Do not commit `*.csv`, `*.parquet`, or `data/` contents
- Do not use `os.path` — use `pathlib.Path`
- Do not use `print` in production code — use `logging`
- Do not hardcode absolute paths, secrets, or API keys
- Do not shuffle time-series data for ML splits

## Cursor-Specific Resources

- **Rules:** `.cursor/rules/` — auto-applied conventions per file type
- **Skills:** `.cursor/skills/checkpoint-guide/` and `.cursor/skills/ibge-sidra-etl/`

## Key Reference

- Raw data: `data/ibge_pam_raw_dataset.csv` — SIDRA 5457 wide-format export
- Legacy splitter (reference only): `poc/ibge/pam/split_table.py`
- Analysis patterns: `poc/ibge/pam/notebooks/raw.ipynb`
- Full project spec: `README.md`
