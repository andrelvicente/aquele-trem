# CP5 — Predição de Produção Agrícola (MG)

**Status: Concluído.** O protocolo de seleção vigente é a [v6](results-v6/) ([analysis-v6.md](analysis-v6.md), ADR 011). A [v5](results-v5/) permanece como evidência do protocolo anterior, em que `best_model` saía do RMSE de teste.

Previsão de `quantidade_produzida` por município e cultura com validação temporal estrita (treino ≤2019, teste 2020–2025). A v5 estende o teste em um ano (ADR 006); v1–v4 usavam teste 2020–2024 e permanecem arquivadas.

## Escopo

| Dimensão | Valor |
|----------|-------|
| Estado | MG (`municipios.estado == "MG"`) |
| Culturas | café, café arábica, café canephora, cana-de-açúcar, milho, soja |
| Target | `quantidade_produzida` |
| Modelos | Regressão Linear, XGBoost, Ridge, `linear_within`, baseline de persistência (ŷ = y(t−1)) |
| Estratégia | Panel pooling — um modelo por (cultura × algoritmo) |

## Features usadas na v6

A v6 usa as mesmas onze colunas abaixo. Textos anteriores chamaram esse conjunto de “features da v4”. O nome histórico fica; a execução vigente é a v6. `rolling_mean_5` só fecha a partir de 2005, então o primeiro ano com a linha completa é 2005, não 2003.

| Feature | Descrição |
|---------|-----------|
| `lag_1`, `lag_2`, `lag_3` | Produção em t−1, t−2, t−3 |
| `rolling_mean_3` | Média móvel de 3 anos (t−3 a t−1) |
| `rolling_mean_5` | Média móvel de 5 anos (t−5 a t−1) |
| `ano` | Tendência linear |
| `delta_pct` | Variação interanual: lag_1/lag_2 − 1 |
| `area_plantada_lag_1` | Área plantada em t−1 (PAM, ffill por série) |
| `area_colhida_lag_1` | Área colhida em t−1 (PAM, ffill por série) |
| `rendimento_medio_lag_1` | Rendimento médio em t−1 (PAM, ffill por série) |
| `mun_baseline` | Média histórica de produção por município (treino only) |

**Nota:** `features_ml` (CP3) **não** é usada — evita vazamento temporal.  
**Nota:** `linear_within` é exploratório — equivalente a OLS com `mun_baseline` como feature.

## Split temporal

| Conjunto | Anos | Observação |
|----------|------|------------|
| Treino | até 2019 | O primeiro ano com `rolling_mean_5` completo é 2005 |
| Teste | 2020–2025 | No one-step, os lags usam o ano anterior observado. Na cadeia da v6, área e rendimento ficam em 2019 (ADR 011). |

## Pipeline

```bash
python -m db.loaders       # pré-requisito: producao_agricola populada
python -m ml.prediction    # gera report.json + plots/ em data/processed/prediction/
```

Código principal: `ml/prediction/loader.py`, `features.py`, `model.py`, `metrics.py`, `visualize.py`.

## Métricas

| Métrica | Interpretação |
|---------|---------------|
| MAE | Erro absoluto médio (mesma unidade da produção) |
| RMSE | Raiz do erro quadrático médio (penaliza outliers) |
| R² | Proporção da variância explicada no teste (pooled) |
| R² within | R² após demean por município — **métrica principal para banca** |
| MAE relativo | MAE / média(y_true) — comparável entre culturas |

Comparativo por cultura e modelo. `best_model` é o menor `rmse_validacao` de 2018–2019, não o menor RMSE do teste (ADR 011).

## DoD (checklist)

- [x] Previsões persistidas em `predicoes`
- [x] Comparativo de 5 modelos × 6 culturas
- [x] Validação temporal estrita (sem shuffle)
- [x] Métricas enriquecidas (R² within, MAE relativo)
- [x] Diagnósticos de cobertura + multi-step
- [x] Plots HTML arquivados
- [x] ADRs 002–006 + análises v1–v5 + analysis-final

## Saídas

| Artefato | Local ativo | Arquivo histórico |
|----------|-------------|-------------------|
| Relatório JSON | `data/processed/prediction/report.json` | `results-v1/` … `results-v6/` |
| Plots HTML | `data/processed/prediction/plots/` | `results-v6/plots/` |
| Previsões | Tabela `predicoes` (PostgreSQL) | — |

## Histórico de versões

| Versão | Foco |
|--------|------|
| v1 | Baseline temporal; R² pooled inflado |
| v2 | Tuning XGBoost, R² within, multi-step |
| v3 | Features PAM exógenas, linear_within |
| v4 | ffill PAM, plots, coverage_by_cultura |
| v5 | Teste 2020–2025 (ADR 006) — **canônica** |

## Documentos relacionados

- [analysis-final.md](analysis-final.md) — síntese TCC (leitura principal)
- [analysis-v1.md](analysis-v1.md) — análise crítica v1
- [analysis-v2.md](analysis-v2.md) — comparativo v1 vs v2
- [analysis-v3.md](analysis-v3.md) — comparativo v2 vs v3
- [analysis-v4.md](analysis-v4.md) — comparativo v3 vs v4
- [analysis-v5.md](analysis-v5.md) — teste 2020–2025
- [../decisions/006-extend-period-to-2025.md](../decisions/006-extend-period-to-2025.md)
- [../decisions/002-panel-pooling-temporal-features.md](../decisions/002-panel-pooling-temporal-features.md)
- [../decisions/003-xgboost-tuning-cp5.md](../decisions/003-xgboost-tuning-cp5.md)
- [../decisions/004-v3-exogenous-features.md](../decisions/004-v3-exogenous-features.md)
- [../decisions/005-pam-forward-fill-cp5-v4.md](../decisions/005-pam-forward-fill-cp5-v4.md)
