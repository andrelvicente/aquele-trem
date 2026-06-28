# ADR 003: Tuning XGBoost e métricas enriquecidas para predição (CP5 v2)

## Status

Aceito

## Contexto

A execução v1 do CP5 (`docs/cp5-prediction/results-v1/`) revelou que o XGBoost com hiperparâmetros fixos (`max_depth=6`, `n_estimators=100`) **perdia sistematicamente** para Regressão Linear e, em soja e cana-de-açúcar, era 2–3× pior que a baseline de persistência (`ŷ = y(t−1)`).

Além disso, o R² pooled (0,97–0,98 para soja/cana) inflava a percepção de qualidade ao capturar variância cross-sectional entre municípios, não dinâmica temporal within-municipality.

## Decisão

1. **XGBoost tuning com validação interna:**
   - Treino efetivo: anos ≤ 2017
   - Validação interna: 2018–2019 (sem usar teste 2020–2024)
   - Grid `max_depth` ∈ {2, 3, 4}; selecionar menor RMSE na validação
   - Early stopping (`rounds=10`) na etapa de seleção e ajuste final
   - Refit no treino completo (≤2019) com `n_estimators` = `best_iteration + 1`

2. **Métricas enriquecidas no `report.json`:**
   - `r2_within`: R² após demean por município
   - `mae_relative`: MAE / média(y_true)
   - `feature_importances`: coeficientes normalizados (LR/Ridge) ou gain (XGBoost)

3. **Novo modelo Ridge** (`RidgeCV`, alphas=[0.1, 1, 10, 100], TimeSeriesSplit n=3) como alternativa regularizada ao OLS.

4. **Diagnósticos de cobertura** para café arábica/canephora (inversão treino < teste).

5. **Simulação multi-step** encadeada no período de teste 2020–2024 (dados PAM disponíveis até 2024).

## Consequências

- XGBoost melhora para milho (passa a ser `best_model` na v2) mas permanece inferior em soja/cana
- R² within negativo em todas as culturas confirma que R² pooled era enganoso
- Ridge ≈ OLS (alpha selecionado alto em café/soja) — regularização não altera conclusões
- Resultados arquivados em `docs/cp5-prediction/results-v2/`
- Análise comparativa em `docs/cp5-prediction/analysis-v2.md`

## Referências

- Análise v1: `docs/cp5-prediction/analysis-v1.md`
- Código: `ml/prediction/model.py`, `ml/prediction/metrics.py`
- ADR panel pooling: `docs/decisions/002-panel-pooling-temporal-features.md`
