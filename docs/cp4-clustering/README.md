# CP4 — Clustering de Municípios (MG)

Agrupamento de municípios mineiros por perfil agrícola, **uma execução por cultura**, usando features do CP3.

## Escopo

| Dimensão | Valor |
|----------|-------|
| Estado | MG (`municipios.estado == "MG"`) |
| Culturas | café, café arábica, café canephora, cana-de-açúcar, milho, soja |
| Algoritmos | K-Means (k=2–10, seleção por Silhouette) + DBSCAN (grade eps/min_samples) |
| Features | 6 colunas de `features_ml` (ver abaixo) |

## Features de entrada

| Coluna | Fonte | Descrição |
|--------|-------|-----------|
| `produtividade_media` | `rendimento_medio` | Média aritmética 2000–2024 |
| `cagr` | `quantidade_produzida` | Taxa de crescimento anual (v2: OLS log-linear; v1: ponto-a-ponto) |
| `volatilidade` | `quantidade_produzida` | Desvio-padrão amostral (ddof=1) |
| `cv` | `quantidade_produzida` | Coeficiente de variação (std/mean) |
| `area_media` | `area_plantada` | Média aritmética |
| `valor_medio` | `valor_producao` | Média aritmética |

Pré-processamento: `StandardScaler` por cultura; municípios com qualquer feature nula são descartados.

## Pipeline

```bash
python -m ml.features      # pré-requisito: features_ml populada
python -m ml.clustering    # gera report.json + HTML em data/processed/clustering/
```

Código principal: `ml/clustering/loader.py`, `model.py`, `preprocess.py`, `naming.py`, `visualize.py`.

## Métricas (v2)

| Métrica | Interpretação |
|---------|---------------|
| Silhouette | Maior é melhor (coesão vs separação) |
| Davies-Bouldin | Menor é melhor |
| Calinski-Harabasz | Maior é melhor (variância entre/dentro clusters) |
| `pca_variance_explained` | Variância explicada por PC1 e PC2 |
| `multicollinearity_warning` | `true` se PC1 > 60% |
| `silhouette_plateau` | Valores de k com Silhouette ≥ 95% do máximo |
| `coverage_warning` | `true` se >50% dos municípios descartados por features incompletas |

## Saídas

| Artefato | Local ativo | Arquivo histórico |
|----------|-------------|-------------------|
| Relatório JSON | `data/processed/clustering/report.json` | `results-v1/`, `results-v2/` |
| PCA/t-SNE HTML | `data/processed/clustering/*.html` | `results-v1/plots/`, `results-v2/plots/` |
| Atribuições | Tabela `clusters` (PostgreSQL) | — |

## Versionamento

| Versão | Descrição | Local |
|--------|-----------|-------|
| v1 | CAGR ponto-a-ponto; DBSCAN noise ≤50%; métricas Silhouette + DB | [results-v1/](results-v1/) |
| v2 | CAGR OLS; DBSCAN noise ≤15%; Calinski-Harabasz; PCA variance; coverage_warning | [results-v2/](results-v2/) |

## Documentos relacionados

- [analysis-v1.md](analysis-v1.md) — Análise crítica dos resultados v1
- [analysis-v2.md](analysis-v2.md) — Análise crítica dos resultados v2
- [../decisions/001-cagr-robust-log-ols.md](../decisions/001-cagr-robust-log-ols.md) — ADR do CAGR robusto
