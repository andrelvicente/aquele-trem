---
name: research-docs
description: Document ML experiments, critical findings, and versioned results for TCC thesis defense. Use when running clustering/prediction pipelines, changing features, archiving results, or writing analysis in docs/.
---

# Research Documentation Skill

## When to use

- After running `python -m ml.clustering`, `python -m ml.features`, or prediction pipelines
- When changing feature formulas, hyperparameters, or evaluation metrics
- Before re-executing a pipeline after code changes
- When the user asks for analysis, critical review, or thesis-ready documentation

## Workflow

### 1. Before re-running (archive current version)

```bash
# Example for clustering v1 → v2
mkdir -p docs/cp4-clustering/results-v1/plots
cp data/processed/clustering/report.json docs/cp4-clustering/results-v1/
cp data/processed/clustering/*.html docs/cp4-clustering/results-v1/plots/
```

Increment version number (`v1`, `v2`, ...) for each archived snapshot.

### 2. After running (document findings)

1. Read `data/processed/{area}/report.json`
2. Create or update `docs/cp{N}-{area}/analysis-v{N}.md` using the checklist below
3. If a design decision changed, add ADR in `docs/decisions/`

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

- [ ] Train/test split years (≤2019 / 2020–2024)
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

## File locations

| Content | Path |
|---------|------|
| Master index | `docs/index.md` |
| Conventions | `docs/conventions.md` |
| CP4 clustering | `docs/cp4-clustering/` |
| ADRs | `docs/decisions/` |
| Active outputs | `data/processed/{area}/` |
| Archived snapshots | `docs/cp{N}-*/results-v{N}/` |

## Rules

- Never delete archived results in `docs/**/results-v*/`
- Write analysis in Portuguese for thesis use
- Active outputs in `data/processed/clustering/` are gitignored; archive to `docs/` before committing
- Document failures and limitations, not only successes

## Reference example

See `docs/cp4-clustering/analysis-v1.md` for a complete critical analysis template.
