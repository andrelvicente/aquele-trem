---
name: research-docs
description: Document ML experiments, critical findings, and versioned results for TCC thesis defense. Use when running clustering/prediction pipelines, changing features, archiving results, or writing analysis in docs/.
---

# Research Documentation Skill

## Workflow

### 1. Before re-running (archive current version)

```bash
mkdir -p docs/cp4-clustering/results-vN/plots
cp data/processed/clustering/report.json docs/cp4-clustering/results-vN/
cp data/processed/clustering/*.html docs/cp4-clustering/results-vN/plots/
```

`vN` is the next unused version. Never replace an existing `results-v*` directory. The run also writes `estimator.joblib` beside the active report. Copy the report, not the joblib. The archived `report.json` keeps `estimator_sha256`. `*.joblib` stays out of git.

### 2. After running (document findings)

1. Read `data/processed/{area}/report.json`
2. Create or update `docs/cp{N}-{area}/analysis-v{N}.md` using the checklist below
3. If a design decision changed, add ADR in `docs/decisions/`

### Evaluation protocol

ADR 011 is the selection protocol: year-expanding Ridge folds, `best_model` from 2018–2019, and multi-step area/yield frozen at the last train year. The archived prediction report for that protocol is `docs/cp5-prediction/results-v6/`. Archive `results-v*` before a later re-run.

### 3. Analysis checklist (clustering)

- [ ] Run ID, estado, rows persisted
- [ ] Coverage table: municipios_used vs municipios_dropped per cultura
- [ ] Metrics: Silhouette, Davies-Bouldin, Calinski-Harabasz (K-Means + DBSCAN)
- [ ] k_selected and silhouette_plateau (alternative k values)
- [ ] pca_variance_explained and multicollinearity_warning
- [ ] coverage_warning crops (dropout > 50%)
- [ ] Cluster names and interpretability
- [ ] Limitations for thesis defense
- [ ] Links to `results-v{N}/report.json` and `plots/`

### 4. Analysis checklist (features)

- [ ] Formula documentation (match `ml/features/compute.py`)
- [ ] ADR if formula changed from previous version
- [ ] Impact on downstream clustering/prediction

### 5. Analysis checklist (prediction — CP5+)

- [ ] Train/test split years (≤2019 / 2020–2025)
- [ ] MAE, RMSE, R² per cultura and model
- [ ] Baseline vs primary model comparison

## ADR template

Create `docs/decisions/NNN-short-title.md`:

```markdown
# ADR NNN: Title

## Status
Aceito | Proposto | Substituído por ADR MMM

## Contexto
Why the change was needed.

## Decisão
What was changed (file, function, constant).

## Consequências
Reprocessing steps, metric impact, version comparison.
```

## Rules

- Never delete archived results in `docs/**/results-v*/`
- Write analysis in Portuguese for thesis use
- Active outputs in `data/processed/clustering/` are gitignored; archive to `docs/` before committing
- Document failures and limitations, not only successes

## Reference example

See `docs/cp4-clustering/analysis-v1.md` for a complete critical analysis template.
