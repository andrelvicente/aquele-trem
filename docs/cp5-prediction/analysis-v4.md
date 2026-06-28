# CP5 — Análise Comparativa v3 vs v4

**Run ID v4:** `897af7a0-93d4-41f2-a984-10180a02c8d1`  
**Estado:** MG | **Linhas persistidas v4:** 70.620 (v3: 70.620)  
**Artefatos:** [results-v3/report.json](results-v3/report.json) | [results-v4/report.json](results-v4/report.json) | [results-v4/plots/](results-v4/plots/)  
**ADR:** [../decisions/005-pam-forward-fill-cp5-v4.md](../decisions/005-pam-forward-fill-cp5-v4.md)

## Resumo executivo

A v4 implementa forward-fill PAM por série `(municipio_id, cultura_id)` antes dos lags exógenos (ADR 005), adiciona diagnóstico `coverage_by_cultura` para todas as culturas e gera plots HTML (scatter + séries temporais). **O ffill não alterou cobertura nem métricas** em relação à v3 — a limitação não são lacunas pontuais de PAM, e sim municípios **sem histórico PAM observável** e/ou **produção insuficiente para lags temporais**. A v4 permanece canônica por integrar visualizações e diagnósticos completos; métricas científicas são equivalentes à v3.

---

## Mudança metodológica v3 → v4

| Dimensão | v3 | v4 |
|----------|----|----|
| PAM exógeno | lag strict (NaN descarta linha) | ffill por série + lag |
| Diagnósticos | café (inversão treino/teste) | + `coverage_by_cultura` (6 culturas) |
| Visualizações | — | scatter + timeseries HTML por cultura (best_model) |
| Métricas | baseline | **Idênticas à v3** |

---

## Cobertura: v3 vs v4 (teste 2020–2024)

| Cultura | Teste v3 | Teste v4 | Δ | Meta ADR 005 |
|---------|----------|----------|---|--------------|
| soja | 1.134 | 1.134 | 0 | ≥ 3.000 **não atingida** |
| milho | 4.213 | 4.213 | 0 | ~4.200 **atingida** |
| cana-de-açúcar | 3.559 | 3.559 | 0 | ~3.500 **atingida** |
| café | 2.546 | 2.546 | 0 | — |
| café arábica | 2.390 | 2.390 | 0 | — |
| café canephora | 282 | 282 | 0 | documentar |

**Causa raiz:** em soja, 64% dos municípios MG não têm produção/PAM contínuos suficientes (concentração no Triângulo Mineiro — mesmo achado do CP4). Ffill só propaga valores **já observados**; não cria histórico onde nunca houve registro.

---

## Métricas v4 — melhor modelo por cultura (inalteradas vs v3)

| Cultura | Best | RMSE | R² within (ridge) | MAE rel. |
|---------|------|------|-------------------|----------|
| café | ridge | 2.279 | -0,324 | 0,283 |
| café arábica | xgboost | 2.365 | -0,029 | 0,298 |
| café canephora | persistence | 323 | -0,317 | 0,281 |
| cana-de-açúcar | persistence | 75.173 | **+0,106** | 0,113 |
| milho | xgboost | 9.601 | -0,073 | 0,271 |
| soja | persistence | 12.728 | **+0,218** (ridge) | 0,142 |

---

## Novos artefatos v4

| Artefato | Local |
|----------|-------|
| Relatório | [results-v4/report.json](results-v4/report.json) |
| Plots (12 HTML) | [results-v4/plots/](results-v4/plots/) — scatter + timeseries por cultura |
| Cobertura | `diagnostics.coverage_by_cultura` no report |

---

## Conclusão v4

1. **Ffill PAM:** implementado corretamente (train-safe), mas **sem ganho de cobertura** — documentar como limitação de dados, não falha de implementação.
2. **R² within positivo** em cana (+0,11) e soja (+0,22) preservado da v3.
3. **Plots** fecham gap vs CP4 (convenção `docs/conventions.md`).
4. **Versão canônica do CP5:** v4 (v1–v3 permanecem como histórico evolutivo).

---

## Artefatos

- v3: [results-v3/report.json](results-v3/report.json) | [analysis-v3.md](analysis-v3.md)
- v4: [results-v4/report.json](results-v4/report.json) | [results-v4/plots/](results-v4/plots/)
- Síntese TCC: [analysis-final.md](analysis-final.md)
- ADR: [../decisions/005-pam-forward-fill-cp5-v4.md](../decisions/005-pam-forward-fill-cp5-v4.md)
