# ADR 013: Agrupamento só com produtividade, CAGR e CV

## Status

Aceito

## Contexto

A matriz vigente de `ml/features/compute.py` tem seis colunas. Área média, valor médio e volatilidade em toneladas acompanham o tamanho do município. O K-Means da v5 escolhe K = 2 e o nome automático fala em escala. Faltava medir se a partição muda quando essas três colunas saem.

## Decisão

`python -m ml.clustering` continua com as seis colunas e grava em `data/processed/clustering/`. `--feature-set relative` usa só `produtividade_media`, `cagr` e `cv`, já gravadas em `features_ml`. Não recalcula feature e não mexe na predição. Essa corrida grava outro `report.json`, em `data/processed/clustering-relative/`, e não faz upsert em `clusters`, para a execução de maior `id` continuar sendo a v5 (ADR 010). O K segue o maior Silhouette entre 2 e 10. K escolhido à mão está fora. O arquivo arquivado é `docs/cp4-clustering/results-v6/report.json`. `estimator.joblib` não entra no git.

## Consequências

A tela de clusters permanece em `docs/cp4-clustering/results-v5/report.json`. A v6 é teste de sensibilidade. Município com área nula e as três colunas relativas preenchidas entra nesta corrida e continua fora da v5.

## Referências

- `ml/clustering/constants.py`
- `ml/clustering/__main__.py`
- ADR 010
