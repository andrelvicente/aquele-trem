# ADR 004: Features exógenas PAM, mun_baseline e within estimator (CP5 v3)

## Status

Aceito

## Contexto

A execução v2 do CP5 (`docs/cp5-prediction/results-v2/`) confirmou que R² within é **negativo em todas as culturas**, apesar de R² pooled elevado (0,87–0,98). A importância de features mostrou domínio de `ano` (96–99% em 4 culturas) — os modelos capturam tendência agregada e escala cross-sectional, não dinâmica temporal local.

Limitações remanescentes identificadas em `analysis-v2.md`:

1. Features exclusivamente temporais em `quantidade_produzida`
2. Nenhum sinal agronômico exógeno (área plantada, produtividade)
3. Pooling cross-sectional sem estimador within explícito
4. Café arábica/canephora com treino insuficiente (3 anos efetivos)

## Decisão

1. **Features exógenas do PAM (train-safe via lag):**
   - `area_plantada_lag_1`, `area_colhida_lag_1`, `rendimento_medio_lag_1`
   - `delta_pct` = `lag_1 / lag_2 − 1` (momentum interanual)
   - `mun_baseline` = média de `quantidade_produzida` por município, computada **somente no treino** e mergeada no teste

2. **Novo modelo `linear_within`:**
   - Demean do target por município usando médias do treino
   - OLS nos resíduos; previsão re-adiciona a média do município
   - Otimiza diretamente variação temporal intra-município (alinhado a R² within)

3. **XGBoost:** expandir grid `max_depth` para `{2, 3, 4, 5}`

4. **Documentação:** café arábica/canephora marcados como não confiáveis na `analysis-v3.md` (treino insuficiente; sem mudança de código)

## Consequências

- Total de features: 11 (`lag_1`, `lag_2`, `lag_3`, `rolling_mean_3`, `rolling_mean_5`, `ano`, `delta_pct`, `area_plantada_lag_1`, `area_colhida_lag_1`, `rendimento_medio_lag_1`, `mun_baseline`). A contagem anterior de 12 contava `mun_baseline` duas vezes.
- `features_ml` (CP3) continua **fora** do pipeline — evita vazamento temporal
- Resultados arquivados em `docs/cp5-prediction/results-v3/`
- Análise comparativa em `docs/cp5-prediction/analysis-v3.md`

## Referências

- Análise v2: `docs/cp5-prediction/analysis-v2.md`
- ADR v2: `docs/decisions/003-xgboost-tuning-cp5.md`
- Código: `ml/prediction/features.py`, `ml/prediction/model.py`, `ml/prediction/loader.py`
