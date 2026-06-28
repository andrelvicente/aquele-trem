# ADR 002: Panel pooling e features temporais para predição (CP5)

## Status

Aceito

## Contexto

O CP5 prevê previsão de `quantidade_produzida` por município e cultura com Regressão Linear e XGBoost. O dataset possui 1.662 municípios × 6 culturas × 25 anos (~249.300 linhas em `producao_agricola`), tornando inviável ajustar um modelo por série individual.

As features agregadas do CP3 (`features_ml`) são calculadas sobre toda a janela 2000–2024 e **não podem** ser usadas na predição temporal sem vazamento de informação futura.

## Decisão

1. **Panel pooling:** um modelo por par (cultura × algoritmo), treinado com todas as observações de municípios de MG daquela cultura. Total: 18 modelos (6 culturas × 3 algoritmos).

2. **Features exclusivamente temporais**, calculadas por série `(municipio_id, cultura_id)` antes do split:
   - `lag_1`, `lag_2`, `lag_3` — produção em t−1, t−2, t−3
   - `rolling_mean_3` — média móvel de 3 anos (t−3 a t−1)
   - `rolling_mean_5` — média móvel de 5 anos (t−5 a t−1)
   - `ano` — tendência linear

3. **Split temporal estrito:**
   - Treino: anos ≤ 2019 (primeiras linhas com lag completo a partir de 2003)
   - Teste: 2020–2024 (lags baseados em valores reais; sem forecast multi-step)

4. **Baseline de persistência:** `ŷ(t) = y(t−1)` como referência naive obrigatória em forecasting de séries temporais.

5. **Target:** `quantidade_produzida`; campo `variavel` em `predicoes` permite extensão futura.

## Consequências

- `features_ml` permanece exclusiva do clustering (CP4); CP5 não depende dela
- Previsões são comparáveis entre modelos por cultura via MAE, RMSE e R² no período 2020–2024
- Municípios com séries curtas ou lacunas perdem linhas de treino/teste após drop de NaN
- Resultados arquivados em `docs/cp5-prediction/results-v1/`

## Referências

- Plano CP5: `.cursor/plans/cp5_prediction_pipeline_a0548460.plan.md`
- Código: `ml/prediction/`
- Padrão temporal: `.cursor/rules/ml-patterns.mdc`
