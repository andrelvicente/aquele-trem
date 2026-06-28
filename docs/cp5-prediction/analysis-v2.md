# CP5 — Análise Comparativa v1 vs v2

**Run ID v2:** `d5214f6b-1823-4bff-9562-8151c26f8793`  
**Estado:** MG | **Linhas persistidas v2:** 101.832 (v1: 76.374)  
**Artefatos:** [results-v1/report.json](results-v1/report.json) | [results-v2/report.json](results-v2/report.json)  
**ADR:** [../decisions/003-xgboost-tuning-cp5.md](../decisions/003-xgboost-tuning-cp5.md)

## Resumo executivo

A v2 implementa as recomendações da análise crítica v1: métricas within-panel, tuning de XGBoost, Ridge, importância de features, diagnósticos de cobertura e simulação multi-step. O achado mais relevante para a defesa é que **R² within é negativo em todas as culturas**, confirmando que o R² pooled (0,87–0,98) mede principalmente diferenças de escala entre municípios, não capacidade de prever variação temporal. O tuning melhorou XGBoost no milho (agora `best_model`), mas soja e cana continuam com persistência superior ao boosting.

---

## Mudanças metodológicas v1 → v2

| Dimensão | v1 | v2 |
|----------|----|----|
| Modelos | LR, XGBoost, Persistence | + Ridge |
| XGBoost | max_depth=6 fixo | Grid {2,3,4} + early stopping |
| Métricas | MAE, RMSE, R² | + R² within, MAE relativo |
| Diagnósticos | — | Cobertura café + multi-step |
| Feature importances | — | Por modelo/cultura |

---

## Métricas v2 completas

| Cultura | Modelo | RMSE | R² | R² within | MAE rel. | Best |
|---------|--------|------|-----|-----------|----------|------|
| café | ridge | 1.835 | 0,870 | -0,501 | 0,253 | **✓** |
| café | xgboost | 2.079 | 0,833 | -0,308 | 0,307 | |
| café | persistence | 2.320 | 0,792 | -1,626 | 0,290 | |
| café arábica | ridge | 1.826 | 0,870 | -0,490 | 0,319 | **✓** |
| café arábica | xgboost | 1.964 | 0,850 | -0,439 | 0,325 | |
| café canephora | persistence | 83,4 | 0,913 | -1,061 | 0,281 | **✓** |
| café canephora | ridge | 89,8 | 0,899 | -0,935 | 0,397 | |
| cana-de-açúcar | ridge | 67.449 | 0,982 | -0,098 | 0,167 | **✓** |
| cana-de-açúcar | persistence | 68.848 | 0,981 | -0,096 | 0,113 | |
| cana-de-açúcar | xgboost | 201.242 | 0,838 | -0,226 | 0,264 | |
| milho | xgboost | 9.985 | 0,877 | -0,201 | 0,281 | **✓** |
| milho | ridge | 10.208 | 0,871 | -0,363 | 0,266 | |
| soja | ridge | 6.126 | 0,976 | -0,058 | 0,180 | **✓** |
| soja | persistence | 6.598 | 0,972 | -0,257 | 0,142 | |
| soja | xgboost | 15.098 | 0,852 | -0,064 | 0,278 | |

---

## Comparativo v1 vs v2 — XGBoost

| Cultura | RMSE XGB v1 | RMSE XGB v2 | Δ | Melhorou? |
|---------|-------------|-------------|---|-----------|
| café | 2.131 | 2.079 | -2,4% | Marginal |
| café arábica | 2.014 | 1.964 | -2,5% | Marginal |
| café canephora | 142,7 | 129,4 | -9,3% | Sim |
| cana-de-açúcar | 200.252 | 201.242 | +0,5% | Não |
| milho | 12.063 | **9.985** | **-17,2%** | **Sim — agora best_model** |
| soja | 15.880 | 15.098 | -4,9% | Marginal (ainda 2,5× pior que persistence) |

**Hiperparâmetros selecionados:** `max_depth=2` em todas as culturas; `n_estimators` entre 24–49 (early stopping).

---

## Achado central: R² within negativo

| Cultura | R² pooled (LR) | R² within (LR) | Gap |
|---------|----------------|----------------|-----|
| soja | 0,976 | -0,058 | **1,03** |
| cana-de-açúcar | 0,982 | -0,098 | **1,08** |
| milho | 0,871 | -0,363 | **1,23** |
| café | 0,870 | -0,501 | **1,37** |
| café arábica | 0,870 | -0,490 | **1,36** |
| café canephora | 0,899 | -0,935 | **1,83** |

**Interpretação para a banca:** os modelos explicam bem *quem produz mais* (efeito cross-sectional), mas **não explicam bem como a produção de cada município varia ao longo do tempo**. Isso é consistente com a dominância de `ano` (tendência) e médias móveis como features, que capturam nível e tendência agregada, não choques anuais locais.

---

## Importância de features (v2)

| Cultura | Feature dominante (LR/Ridge) | % importância |
|---------|------------------------------|---------------|
| soja | `ano` | 97,0% |
| milho | `ano` | 96,2% |
| cana-de-açúcar | `ano` | 99,8% |
| café arábica | `ano` | 97,1% |
| café | `lag_2` | 41,9% |
| café canephora | `rolling_mean_5` | 48,9% |

XGBoost atribui mais peso a `lag_1` e `rolling_mean_3`, mas sem superar LR/Ridge no RMSE global (exceto milho).

---

## Diagnóstico: inversão treino < teste (café arábica/canephora)

| Cultura | Raw rows/ano | Feature rows/ano (treino) | Feature rows/ano (teste) |
|---------|--------------|---------------------------|--------------------------|
| café total | 853 (2000–2024) | ~843 (2005–2019) | ~851 (2020–2024) |
| café arábica | 853 (2000–2024) | ~842 (**2017–2019 apenas**) | ~851 (2020–2024) |
| café canephora | 853 (2000–2024) | ~842 (**2017–2019 apenas**) | ~851 (2020–2024) |

**Causa raiz:** registros brutos existem para todos os anos, mas `quantidade_produzida` é nula ou zero para arábica/canephora antes de ~2017 em muitos municípios — impossibilitando cálculo de lags. Resultado: **apenas 3 anos de treino efetivo** vs 5 anos de teste.

**Implicação:** modelos de café arábica/canephora são treinados com dados insuficientes; resultados devem ser apresentados com ressalva explícita.

---

## Simulação multi-step (2020–2024 encadeado)

| Cultura | RMSE single-step | RMSE multi-step | Degradação |
|---------|------------------|-----------------|------------|
| café | 1.835 | 1.919 | +4,6% |
| café arábica | 1.828 | 1.872 | +2,4% |
| café canephora | 89,8 | 101,8 | +13,3% |
| cana-de-açúcar | 67.449 | 108.689 | **+60,9%** |
| milho | 10.208 | 12.226 | +19,8% |
| soja | 6.126 | 9.323 | **+52,2%** |

**Interpretação:** a avaliação single-step (oracle lags) **subestima o erro operacional**. Para cana e soja, previsões encadeadas degradam 50–60% — uso em produção exigiria intervalos de confiança e recalibração anual.

---

## Ridge vs OLS

Ridge ≈ OLS em todas as culturas (RMSE idêntico até 4ª casa decimal). Alpha selecionado:
- `100.0`: café, café arábica, soja (regularização forte, coeficientes similares)
- `0.1`: milho, cana, café canephora

**Conclusão:** multicolinearidade entre lags e médias móveis não é o gargalo principal; o problema é falta de sinal preditivo temporal.

---

## Limitações remanescentes para a banca

1. **R² within negativo** — modelos não capturam dinâmica temporal within-municipality
2. **Café arábica/canephora** — treino de 3 anos apenas; resultados não generalizáveis
3. **XGBoost** — ainda perde para persistence em soja (2,5×) e cana (2,9×)
4. **Features temporais only** — sem área plantada, produtividade ou valor (disponíveis no PAM)
5. **Multi-step** — degradação severa em culturas de maior escala (cana, soja)
6. **Dados até 2024** — previsão real 2025+ requer atualização anual do PAM

---

## Recomendações para narrativa da defesa

1. Apresentar R² within como métrica principal (honesta) e R² pooled como contextual
2. Destacar que **persistência é baseline forte** — achado científico válido, não falha
3. Milho como único caso onde XGBoost tuning agrega valor (+17% RMSE vs v1)
4. Propor extensão futura: features de área plantada (`area_plantada` no PAM) como preditor exógeno
5. Demonstrar multi-step como argumento para não usar previsões pontuais sem incerteza

---

## Artefatos

- v1: [results-v1/report.json](results-v1/report.json) | [analysis-v1.md](analysis-v1.md)
- v2: [results-v2/report.json](results-v2/report.json)
- ADR tuning: [../decisions/003-xgboost-tuning-cp5.md](../decisions/003-xgboost-tuning-cp5.md)
- ADR panel pooling: [../decisions/002-panel-pooling-temporal-features.md](../decisions/002-panel-pooling-temporal-features.md)
