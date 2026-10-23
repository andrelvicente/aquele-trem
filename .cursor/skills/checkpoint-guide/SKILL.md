---
name: checkpoint-guide
description: Navigate Aquele Trem checkpoints (CP0–CP9) with objectives, DoD, file targets, and task checklists. Use when implementing a checkpoint, starting CP work, or asking what is needed to close a CP.
---

# Checkpoint Guide

## Instructions

When the user mentions a checkpoint (CP0–CP9):

1. Read `README.md` for the official CP definition
2. State the CP objective and Definition of Done (DoD)
3. List files/modules to create with their target paths
4. Identify PoC reference code (if any)
5. Output a task checklist to close the CP

## Checkpoint Reference

### CP0 — Foundation

**Objective:** Project scaffolding, tooling, database container.

**Tasks:**
- [x] Create directory structure (`etl/`, `db/`, `ml/`, `rag/`, `app/`, `tests/`, `data/processed/`)
- [x] Add `pyproject.toml` (Python 3.12, `requires-python = ">=3.12"`)
- [x] Add `docker-compose.yml` (PostgreSQL 16 + pgvector)
- [x] Add `.env.example`
- [x] Configure `ruff` (`target-version = "py312"`), `mypy` (`python_version = "3.12"`), CI no GitHub Actions

**DoD:** `docker compose up` starts DB; lint and hooks pass. ✅

**Reference:** None.

---

### CP1 — ETL

**Objective:** Extract and normalize IBGE PAM data for Sudeste (analytical focus: MG).

**Tasks:**
- [x] Build SIDRA 5457 extractor in `etl/extractors/sidra_5457.py` (single wide-format CSV, sections `Variável -`)
- [x] Filter Sudeste (MG, SP, RJ, ES) via `etl/transformers/region_filter.py`
- [x] Handle sentinels: `-` → `0.0`, `..` → `None`, `...` → `NaN` (`etl/transformers/sentinels.py`)
- [x] Pivot wide-to-long with 5 variables (`etl/transformers/pivot.py`)
- [x] Output Parquet to `data/processed/pam_sudeste.parquet` via `etl/loaders/parquet_writer.py`
- [x] Generate quality report `data/processed/quality_report.json`
- [x] Add 13 tests in `tests/etl/` (all passing)

**DoD:** Dataset 2000–2025, 6 crops (soja, milho, cana-de-açúcar, café total/arábica/canephora), Sudeste (4 UFs: ES, MG, RJ, SP), 259.272 rows, 0 duplicate keys; transformation tests pass. ✅

**Reference:** `poc/ibge/deprecated_first_poc/split_table.py`, `poc/ibge/deprecated_first_poc/notebooks/raw.ipynb`

---

### CP2 — Database

**Objective:** SQLAlchemy models, Alembic migrations, idempotent load.

**Tasks:**
- [x] Define models in `db/models/`
- [x] Create Alembic migrations for all tables
- [x] Implement load scripts in `db/loaders/`
- [x] Add pgvector HNSW index on `documentos_rag.embedding`
- [x] Add 8 tests in `tests/db/` (all passing)

**Tables:** `municipios`, `culturas`, `producao_agricola`, `features_ml`, `clusters`, `predicoes`, `documentos_rag`

**DoD:** `alembic upgrade head` + load with validated row counts (6 culturas, 1,662 municipios, 259,272 producao rows). ✅

**Reference:** None.

---

### CP3 — Feature Engineering

**Objective:** Compute ML features per municipality/crop.

**Tasks:**
- [ ] Implement features in `ml/features/`: mean productivity, CAGR, volatility, CV, mean area, mean value
- [ ] Persist to `features_ml`
- [ ] Document formulas

**DoD:** `features_ml` populated; formulas documented.

**Reference:** None.

---

### CP4 — Clustering

**Objective:** Group municipalities by agricultural profile.

**Tasks:**
- [x] K-Means with elbow + Silhouette for K selection
- [x] DBSCAN for comparison
- [x] Compute Silhouette and Davies-Bouldin per crop
- [x] Persist to `clusters`; generate PCA/t-SNE visualization

**DoD:** Named clusters; metrics report with visualization. ✅

**Reference:** `ml/constants.py` for `RANDOM_STATE`

---

### CP5 — Prediction

**Objective:** Forecast production with regression models.

**Tasks:**
- [x] Linear Regression, XGBoost, Ridge, linear_within, persistence in `ml/prediction/`
- [x] Temporal + PAM exogenous features (12); forward-fill PAM (v4)
- [x] Train ≤2019, test 2020–2025
- [x] Metrics: MAE, RMSE, R², R² within, MAE relative; persist to `predicoes`
- [x] Coverage diagnostics, multi-step simulation, Plotly HTML plots
- [x] Documentation: ADRs 002–005, analysis v1–v4, analysis-final.md

**DoD:** Predictions persisted; model comparison per crop; archived in `docs/cp5-prediction/results-v5/`. ✅

**Reference:** `ml/constants.py` for `RANDOM_STATE`

---

### CP6 — RAG

**Objective:** Natural-language queries over agricultural data.

**Tasks:**
- [x] Generate analytical documents per (municipality, crop) in `rag/documents/`
- [x] Embed and store in pgvector via `rag/`
- [x] LlamaIndex orchestration (no fine-tuning)
- [x] Implement query → embed → search → context → response with citations

**DoD:** Reference questions return coherent, traceable answers. ✅

**Reference:** `rag/pipeline.py`, `rag/query/engine.py`, `docs/cp6-rag/`

---

### CP8 — Streamlit UI

**Objective:** Streamlit dashboard with four integrated screens.

**Tasks:**
- [ ] Dashboard: MG map by cluster (folium), crop/year filters
- [ ] Municipal analysis: historical series + prediction (Plotly)
- [ ] Clusters view (`st.dataframe`)
- [ ] Chat RAG (`st.chat_message` / `st.chat_input`)

**DoD:** Four screens integrated; `streamlit run app/main.py` runs without errors.

**Reference:** `app/main.py`

---

### CP9 — Integration

**Objective:** End-to-end system from raw data to chat.

**Tasks:**
- [ ] E2E test: raw → ETL → DB → ML → RAG → Streamlit
- [ ] Document reproducibility (seeds, versions, run instructions)
- [ ] Document TCC results

**DoD:** System runnable from zero following README.

**Reference:** All prior CPs.

## Dependency Graph

```
CP0 → CP1 → CP2 → CP3 → CP4 → CP6 → CP8 → CP9
                  CP3 → CP5 ↗
```

CP4 and CP5 can run in parallel after CP3. CP6 requires both CP4 and CP5.
