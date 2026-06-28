# AGENTS.md — Aquele Trem

Guidance for AI coding agents working on this repository.

## Project

TCC (undergraduate thesis): agricultural analytics platform for Minas Gerais municipalities. Hybrid model — 60% scientific / 40% system.

**Capabilities:** ETL, clustering, prediction, RAG natural-language queries, Streamlit dashboard.

## Data Source (strict boundary)

- **IBGE PAM only** — SIDRA table 5457 (`data/ibge_pam_raw_dataset.csv`)
- Single wide-format CSV unifying temporary and permanent crops (no split between 1612/1613 needed)
- `poc/nasa/` exists but is **out of scope** — never reference NASA, climate, or external APIs
- Region: Sudeste — MG, SP, RJ, ES (analytical focus: Minas Gerais)
- Period: 2000–2024
- Crops: soy, corn, sugarcane, coffee (total, arábica, canephora)

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Language | Python 3.12 |
| Data | Pandas, Polars, PostgreSQL |
| ML | Scikit-learn, XGBoost |
| RAG | LlamaIndex, pgvector |
| Backend | SQLAlchemy, Alembic, Pydantic |
| Interface | Streamlit, Plotly, Folium |
| Tooling | ruff, mypy, pytest (CI no GitHub Actions) |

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
├── ml/features/      # Feature engineering (CP3)
├── ml/prediction/    # Linear Regression, XGBoost
├── rag/              # LlamaIndex + pgvector
├── app/              # Streamlit dashboard (CP8)
├── docs/             # Research documentation (CP4+), archived results
├── tests/            # pytest (mirrors source structure)
└── .cursor/
    ├── rules/        # Cursor rules (layer-specific conventions)
    └── skills/       # Cursor skills (checkpoint guide, IBGE ETL)
```

## Coding Conventions

- **Commits:** Conventional Commits — `feat(etl):`, `fix(app):`, `docs:`, etc.
- **Branches:** `feature/cp{N}-{short-description}`
- **Python:** 3.12, type hints, `pathlib.Path`, `logging`, ruff + mypy
- **Config:** 12-factor via environment variables
- **Reproducibility:** `RANDOM_STATE = 42` in `ml/constants.py`
- **Data:** `data/ibge_pam_raw_dataset.csv` is immutable; large files stay out of Git

## Checkpoint Progress

| CP | Name | Status |
|----|------|--------|
| CP0 | Foundation | done |
| CP1 | ETL | done |
| CP2 | Database | done |
| CP3 | Feature Engineering | done |
| CP4 | Clustering | done |
| CP5 | Prediction | pending |
| CP6 | RAG | pending |
| CP8 | Streamlit UI | pending |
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
- Do not overwrite archived results in `docs/**/results-v*/`

## Documentation Protocol

All experiments and discoveries from CP4 onward must be documented for thesis defense.

| Action | Requirement |
|--------|-------------|
| Run ML pipeline | Archive previous version to `docs/cp{N}-*/results-v{N}/` before re-running after code changes |
| Change feature formula | Create ADR in `docs/decisions/NNN-title.md` |
| Critical analysis | Write `docs/cp{N}-*/analysis-v{N}.md` with metrics, limitations, recommendations |
| Visualizations | Preserve HTML plots in `docs/**/results-v*/plots/` |

**Reference:** `docs/index.md`, `docs/conventions.md`, skill `.cursor/skills/research-docs/`, rule `.cursor/rules/docs-conventions.mdc`

## Cursor-Specific Resources

- **Rules:** `.cursor/rules/` — auto-applied conventions per file type
- **Skills:** `.cursor/skills/checkpoint-guide/`, `.cursor/skills/ibge-sidra-etl/`, `.cursor/skills/research-docs/`

## Key Reference

- Raw data: `data/ibge_pam_raw_dataset.csv` — SIDRA 5457 wide-format export
- Legacy splitter (reference only): `poc/ibge/deprecated_first_poc/split_table.py`
- Analysis patterns: `poc/ibge/deprecated_first_poc/notebooks/raw.ipynb`
- Full project spec: `README.md`
- Feature engineering: `python -m ml.features` (requires `producao_agricola` loaded)
