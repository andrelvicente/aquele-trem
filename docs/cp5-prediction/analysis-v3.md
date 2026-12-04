# CP5 — Análise Comparativa v2 vs v3

**Run ID v3:** `95bb45b8-71b6-4659-82f9-d399240c32ff`  
**Estado:** MG | **Linhas persistidas v3:** 70.620 (v2: 101.832)  
**Artefatos:** [results-v2/report.json](results-v2/report.json) | [results-v3/report.json](results-v3/report.json)  
**ADR:** [../decisions/004-v3-exogenous-features.md](../decisions/004-v3-exogenous-features.md)

## Resumo executivo

A v3 adiciona features exógenas do PAM (`area_plantada_lag_1`, `area_colhida_lag_1`, `rendimento_medio_lag_1`), `delta_pct`, `mun_baseline` e o estimador `linear_within`. O achado principal é que **R² within passa a ser positivo em cana-de-açúcar (+0,11) e soja (+0,22)** — primeira evidência de capacidade preditiva temporal real nessas culturas. O trade-off é redução de cobertura: exigir PAM completo descarta municípios com área/rendimento nulos (soja: 1.134 linhas de teste vs 4.243 na v2). Café canephora permanece **não confiável** (154 linhas de treino).

---

## Mudanças metodológicas v2 → v3

| Dimensão | v2 | v3 |
|----------|----|----|
| Features | 6 temporais | 11 (6 temporais + `delta_pct` + 3 lags PAM + `mun_baseline`) |
| Modelos | LR, XGBoost, Ridge, Persistence | + `linear_within` |
| XGBoost grid | max_depth {2,3,4} | max_depth {2,3,4,5} |
| Cobertura | Apenas `quantidade_produzida` | Requer área plantada/colhida e rendimento não nulos |

---

## Cobertura treino/teste (v3)

| Cultura | Treino (≤2019) | Teste (2020–2024) | v2 treino | v2 teste | Inversão |
|---------|----------------|-------------------|-----------|----------|----------|
| café | 8.887 | 2.546 | 12.650 | 4.243 | Não |
| café arábica | 1.366 | 2.390 | 2.526 | 4.243 | **Sim** |
| café canephora | **154** | 282 | 2.526 | 4.243 | **Sim** |
| cana-de-açúcar | 10.942 | 3.559 | 12.650 | 4.243 | Não |
| milho | 12.556 | 4.213 | 12.650 | 4.243 | Não |
| soja | **2.285** | **1.134** | 12.650 | 4.243 | Não |

**Interpretação:** a exigência de PAM completo reduz drasticamente a amostra em café canephora (154 treino) e soja (73% menos teste). Comparações de RMSE entre v2 e v3 **não são diretas** — conjuntos de teste diferentes.

---

## Métricas v3 — melhor modelo por cultura

| Cultura | Best | RMSE | R² | R² within | MAE rel. |
|---------|------|------|-----|-----------|----------|
| café | ridge | 2.279 | 0,866 | -0,324 | 0,283 |
| café arábica | xgboost | 2.365 | 0,885 | -0,008 | 0,298 |
| café canephora | persistence | 323 | 0,918 | -1,061 | 0,281 |
| cana-de-açúcar | persistence | 75.173 | 0,978 | **+0,106** (ridge/LR) | 0,113 |
| milho | xgboost | 9.601 | 0,881 | -0,073 | 0,271 |
| soja | persistence | 12.728 | 0,961 | **+0,218** (ridge/LR) | 0,142 |

---

## Comparativo v2 vs v3 — R² within (modelo pooled LR/Ridge)

| Cultura | R² within v2 (ridge) | R² within v3 (ridge) | Δ | Melhorou? |
|---------|----------------------|----------------------|---|-----------|
| soja | -0,058 | **+0,218** | **+0,28** | **Sim — positivo** |
| cana-de-açúcar | -0,098 | **+0,105** | **+0,20** | **Sim — positivo** |
| milho | -0,363 | -0,185 | +0,18 | Sim |
| café arábica | -0,490 | -0,029 | +0,46 | Sim |
| café | -0,501 | -0,324 | +0,18 | Sim |
| café canephora | -0,935 | -0,317 | +0,62 | Sim (amostra minúscula) |

**Achado central:** features exógenas PAM explicam variação temporal within-municipality em cana e soja — objetivo principal da v3.

---

## Comparativo v2 vs v3 — RMSE (best_model; amostras diferentes)

| Cultura | RMSE best v2 | RMSE best v3 | Nota |
|---------|--------------|--------------|------|
| café | 1.835 (ridge) | 2.279 (ridge) | +24% — subamostra PAM |
| café arábica | 1.826 (ridge) | 2.365 (xgb) | +29% — subamostra |
| café canephora | 83,4 (pers.) | 323 (pers.) | +287% — treino 154 linhas |
| cana-de-açúcar | 67.449 (ridge) | 75.173 (pers.) | +11% — subamostra |
| milho | 9.985 (xgb) | 9.601 (xgb) | **-4%** — comparável |
| soja | 6.126 (ridge) | 12.728 (pers.) | +108% — 73% menos teste |

RMSE absoluto subiu na maioria das culturas por **mudança de cobertura**, não necessariamente por pior modelo. R² within é a métrica correta para avaliar a v3.

---

## Importância de features (v3)

| Cultura | Modelo | Features dominantes | % importância |
|---------|--------|---------------------|---------------|
| café | ridge | `ano` + `delta_pct` | 51% + 41% |
| café arábica | ridge | `ano` + `delta_pct` | 51% + 41% |
| cana-de-açúcar | ridge | `ano` + `delta_pct` + `area_plantada_lag_1` | 55% + 31% + 9% |
| cana-de-açúcar | xgboost | `lag_1` + `area_plantada_lag_1` | 42% + 32% |
| milho | ridge | `ano` + `area_plantada_lag_1` | ver report |
| soja | ridge | `ano` (coef.) | 99% |
| soja | xgboost | `area_colhida_lag_1` + `lag_1` + `area_plantada_lag_1` | 35% + 25% + 14% |

**Mudança vs v2:** em cana, XGBoost passa a priorizar `area_plantada_lag_1` e lags sobre `ano`. R² within positivo em soja/cana ocorre mesmo com `ano` dominando coeficientes OLS — sinal temporal capturado pela combinação de features PAM + delta_pct.

---

## Estimador `linear_within`

| Cultura | RMSE linear_within | RMSE ridge | R² within linear_within |
|---------|-------------------|------------|-------------------------|
| café | 2.279 | 2.279 | -0,324 |
| cana-de-açúcar | 76.009 | 76.009 | +0,105 |
| soja | 14.036 | 14.036 | +0,218 |

Com `mun_baseline` já incluído como feature, `linear_within` ≈ OLS pooled (RMSE idêntico). O ganho de R² within veio das **features exógenas**, não do demeaning isolado. Para a banca: demeaning + mun_baseline é redundante; manter ambos documenta a equivalência teórica (efeitos fixos via feature vs via target).

---

## Café arábica e canephora — resultados não confiáveis

| Cultura | Treino efetivo v3 | Problema |
|---------|-------------------|----------|
| café arábica | 1.366 linhas (2017–2019) | Treino < teste; PAM nulo antes de 2017 |
| café canephora | **154 linhas** (2017–2019) | Treino insuficiente; 50 municípios/ano em 2017 |

**Recomendação para defesa:** apresentar café total, milho, cana e soja como resultados principais. Café arábica/canephora apenas como limitação de dados PAM, **sem** comparar RMSE com outras culturas.

---

## Simulação multi-step (v3)

| Cultura | RMSE single-step | RMSE multi-step | Degradação v3 | Degradação v2 |
|---------|------------------|-----------------|---------------|---------------|
| café | 2.279 | 2.245 | **-1,5%** | +4,6% |
| cana-de-açúcar | 76.009 | 106.853 | +40,6% | +60,9% |
| milho | 9.807 | 10.789 | +10,0% | +19,8% |
| soja | 14.036 | 17.170 | +22,3% | +52,2% |

Features PAM estabilizam multi-step em café; cana/soja ainda degradam, mas menos que v2 em soja.

---

## Limitações remanescentes para a banca

1. **Cobertura reduzida** — PAM completo exclui municípios com área/rendimento nulos
2. **Café canephora** — 154 linhas de treino; resultados descartáveis
3. **R² within ainda negativo** em café e milho (melhorou, mas não positivo)
4. **linear_within redundante** com mun_baseline como feature
5. **Comparabilidade v2↔v3** — RMSE não comparável entre versões (subamostras diferentes)

---

## Recomendações para narrativa da defesa

1. Destacar **R² within positivo em cana e soja** como evidência de sinal agronômico temporal
2. Apresentar importância de `area_plantada_lag_1` / `rendimento_medio_lag_1` como argumento de validade
3. Explicar redução de cobertura como trade-off consciente (dados completos vs amostra ampla)
4. Excluir café canephora da comparação principal
5. Milho como caso onde XGBoost v3 mantém vantagem (-4% RMSE vs v2, amostra similar)

---

## Artefatos

- v2: [results-v2/report.json](results-v2/report.json) | [analysis-v2.md](analysis-v2.md)
- v3: [results-v3/report.json](results-v3/report.json)
- ADR v3: [../decisions/004-v3-exogenous-features.md](../decisions/004-v3-exogenous-features.md)
