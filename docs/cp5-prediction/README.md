# CP5 — Predição de Produção Agrícola (MG)

Previsão de `quantidade_produzida` por município e cultura com validação temporal estrita (treino ≤2019, teste 2020–2024).

## Escopo

| Dimensão | Valor |
|----------|-------|
| Estado | MG (`municipios.estado == "MG"`) |
| Culturas | café, café arábica, café canephora, cana-de-açúcar, milho, soja |
| Target | `quantidade_produzida` |
| Modelos | Regressão Linear, XGBoost, Ridge, `linear_within`, baseline de persistência (ŷ = y(t−1)) |
| Estratégia | Panel pooling — um modelo por (cultura × algoritmo) |

## Features (v3)

| Feature | Descrição |
|---------|-----------|
| `lag_1`, `lag_2`, `lag_3` | Produção em t−1, t−2, t−3 |
| `rolling_mean_3` | Média móvel de 3 anos (t−3 a t−1) |
| `rolling_mean_5` | Média móvel de 5 anos (t−5 a t−1) |
| `ano` | Tendência linear |
| `delta_pct` | Variação interanual: lag_1/lag_2 − 1 |
| `area_plantada_lag_1` | Área plantada em t−1 (PAM) |
| `area_colhida_lag_1` | Área colhida em t−1 (PAM) |
| `rendimento_medio_lag_1` | Rendimento médio em t−1 (PAM) |
| `mun_baseline` | Média histórica de produção por município (treino only) |

## Features temporais (v1/v2 — histórico)

| Feature | Descrição |
|---------|-----------|
| `lag_1`, `lag_2`, `lag_3` | Produção em t−1, t−2, t−3 |
| `rolling_mean_3` | Média móvel de 3 anos (t−3 a t−1) |
| `rolling_mean_5` | Média móvel de 5 anos (t−5 a t−1) |
| `ano` | Tendência linear |

**Nota:** `features_ml` (CP3) **não** é usada — evita vazamento temporal.

## Split temporal

| Conjunto | Anos | Observação |
|----------|------|------------|
| Treino | 2003–2019 | Primeiros anos descartados por lag/rolling incompleto |
| Teste | 2020–2024 | Lags baseados em valores reais (sem multi-step) |

## Pipeline

```bash
python -m db.loaders       # pré-requisito: producao_agricola populada
python -m ml.prediction    # gera report.json em data/processed/prediction/
```

Código principal: `ml/prediction/loader.py`, `features.py`, `model.py`, `metrics.py`.

## Métricas

| Métrica | Interpretação |
|---------|---------------|
| MAE | Erro absoluto médio (mesma unidade da produção) |
| RMSE | Raiz do erro quadrático médio (penaliza outliers) |
| R² | Proporção da variância explicada no teste (pooled) |
| R² within | R² após demean por município — mede fit temporal real |
| MAE relativo | MAE / média(y_true) — comparável entre culturas |

Comparativo por cultura e modelo; `best_model` = menor RMSE no `report.json`.

## Saídas

| Artefato | Local ativo | Arquivo histórico |
|----------|-------------|-------------------|
| Relatório JSON | `data/processed/prediction/report.json` | `results-v1/`, `results-v2/`, `results-v3/` |
| Previsões | Tabela `predicoes` (PostgreSQL) | — |

## Documentos relacionados

- [analysis-v1.md](analysis-v1.md) — análise crítica dos resultados v1
- [analysis-v2.md](analysis-v2.md) — comparativo v1 vs v2
- [analysis-v3.md](analysis-v3.md) — comparativo v2 vs v3 (features exógenas + within)
- [../decisions/002-panel-pooling-temporal-features.md](../decisions/002-panel-pooling-temporal-features.md) — ADR panel pooling + features temporais
- [../decisions/003-xgboost-tuning-cp5.md](../decisions/003-xgboost-tuning-cp5.md) — ADR tuning XGBoost + métricas v2
- [../decisions/004-v3-exogenous-features.md](../decisions/004-v3-exogenous-features.md) — ADR features PAM + linear_within (v3)
