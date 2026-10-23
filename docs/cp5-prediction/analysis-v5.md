# CP5 — Análise v5 (teste 2020–2025)

**Run ID:** `b024f12c-b0eb-4299-b9bb-32a18be6459e`  
**Estado:** MG | **Linhas persistidas:** 84.255  
**Treino:** ≤ 2019 | **Teste:** 2020–2025 (seis anos)  
**Artefatos:** [results-v5/report.json](results-v5/report.json) | [results-v5/plots/](results-v5/plots/)  
**ADR:** [../decisions/006-extend-period-to-2025.md](../decisions/006-extend-period-to-2025.md)

## Resumo executivo

A v5 não muda features nem modelos em relação à v4. A única mudança de desenho é o teste, que passa a incluir 2025. Por isso RMSE e cobertura **não são comparáveis 1:1** com a v4 (teste de cinco anos). O ranking de melhor modelo por RMSE permanece o mesmo: persistência em soja, cana-de-açúcar e café canephora; Ridge no café total; XGBoost em milho e café arábica. O R² within do Ridge continua positivo em soja (+0,33) e cana-de-açúcar (+0,12).

## Cobertura de teste

| Cultura | Treino | Teste v5 | Teste v4 | Δ linhas |
|---------|--------|----------|----------|----------|
| milho | 12.556 | 5.057 | 4.213 | +844 |
| cana-de-açúcar | 10.942 | 4.204 | 3.559 | +645 |
| café | 8.887 | 3.040 | 2.546 | +494 |
| café arábica | 1.366 | 2.844 | 2.390 | +454 |
| soja | 2.285 | 1.373 | 1.134 | +239 |
| café canephora | 154 | 333 | 282 | +51 |

O acréscimo é da ordem de um sexto do teste anterior, coerente com um ano a mais, e não com um salto de cobertura. Café arábica e canephora seguem com treino menor que o teste. Canephora permanece fora da análise principal (154 linhas de treino).

## Métricas v5 (melhor modelo por RMSE)

R² within abaixo é o do **Ridge**, a mesma coluna usada na síntese da v4, não o R² within do modelo de menor RMSE. Persistência pode vencer em RMSE e ainda ter R² within negativo.

| Cultura | Best | RMSE v5 | RMSE v4 | R² pooled | R² within (ridge) | v4 ridge |
|---------|------|---------|---------|-----------|-------------------|----------|
| milho | xgboost | 9.313 | 9.601 | 0,889 | −0,081 | −0,185 |
| cana-de-açúcar | persistence | 73.472 | 75.173 | 0,982 | **+0,123** | +0,105 |
| soja | persistence | 14.024 | 12.728 | 0,963 | **+0,331** | +0,218 |
| café | ridge | 2.296 | 2.279 | 0,858 | −0,521 | −0,324 |
| café arábica | xgboost | 2.364 | 2.365 | 0,856 | −0,135 | −0,029 |
| café canephora | persistence | 354 | 323 | 0,908 | −0,256 | −0,317 |

A queda de RMSE em milho e cana, e a alta em soja, misturam o ano novo com a mudança do tamanho do teste. Não se deve concluir que o modelo “melhorou” ou “piorou” só por esses números.

## Multi-step

A simulação encadeada no teste 2020–2025 (regressão linear) degrada o RMSE em soja (razão 1,20), milho (1,16) e cana-de-açúcar (1,45). Café total (0,94), arábica (0,88) e canephora (0,95) não degradam nessa simulação. O horizonte operacional continua sendo um ano, com lags observados.

## Limitações

- Teste de seis anos: comparação direta com v1–v4 exige filtrar 2020–2024 ou aceitar a ressalva.
- 2025 pode ser dado preliminar do IBGE (export de 23 de outubro de 2026) e sujeito a revisão.
- Café canephora segue com amostra insuficiente.
- R² within do café total piora em relação à v4 (−0,32 → −0,52) na janela mais longa.
- Aviso numérico de matriz mal condicionada no Ridge da cana-de-açúcar (`LinAlgWarning`); o modelo foi ajustado, mas o resultado dessa cultura no Ridge deve ser lido com cautela.

## Artefatos

- v5: [results-v5/report.json](results-v5/report.json) | [results-v5/plots/](results-v5/plots/)
- v4: [results-v4/report.json](results-v4/report.json) | [analysis-v4.md](analysis-v4.md)
- Síntese: [analysis-final.md](analysis-final.md)
