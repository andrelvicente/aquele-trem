# CP5 — Análise Final (Síntese TCC)

**Versão canônica:** v5 (`run_id: b024f12c-b0eb-4299-b9bb-32a18be6459e`)  
**Estado:** MG | **Período:** treino ≤2019, teste 2020–2025  
**Artefatos:** [results-v5/report.json](results-v5/report.json) | [results-v5/plots/](results-v5/plots/) | [analysis-v5.md](analysis-v5.md)

A v5 só estende o teste em um ano (ADR 006). As tabelas abaixo descrevem a v4 (teste 2020–2024) e permanecem como histórico. Números atuais de RMSE, cobertura e R² within estão em [analysis-v5.md](analysis-v5.md). O sinal within positivo em cana e soja se mantém na v5 (Ridge +0,12 e +0,33).

## Resumo executivo

O CP5 implementa previsão de `quantidade_produzida` por município e cultura com validação temporal estrita, evoluindo em quatro versões (v1→v4). A contribuição científica principal não é R² pooled elevado (0,87–0,98), mas a descoberta de que **R² within negativo** nas versões iniciais indicava ausência de sinal temporal real — corrigido parcialmente na v3/v4 com features exógenas PAM, alcançando **R² within positivo em cana-de-açúcar (+0,11) e soja (+0,22)**. A persistência (`ŷ = y(t−1)`) permanece baseline forte; XGBoost agrega valor principalmente no milho.

---

## Evolução metodológica v1 → v4

| Versão | Foco | Achado principal |
|--------|------|------------------|
| v1 | LR + XGBoost fixo, 6 features temporais | R² alto, XGBoost overfit; R² within negativo |
| v2 | Tuning XGBoost, Ridge, R² within, multi-step | R² within negativo em todas; métricas honestas |
| v3 | + PAM exógeno, mun_baseline, delta_pct, linear_within | R² within **positivo** em cana/soja; cobertura reduzida |
| v4 | ffill PAM, plots, coverage_by_cultura | Métricas = v3; visualizações; diagnóstico completo |

---

## Cobertura final (v4)

| Cultura | Treino | Teste | Tier defesa | Confiabilidade |
|---------|--------|-------|-------------|----------------|
| milho | 12.556 | 4.213 | **Principal** | Alta (~99% MG) |
| cana-de-açúcar | 10.942 | 3.559 | **Principal** | Alta |
| soja | 2.285 | 1.134 | **Principal** | Média (sub-região sojeira) |
| café total | 8.887 | 2.546 | **Principal** | Média |
| café arábica | 1.366 | 2.390 | Ressalva | Treino < teste |
| café canephora | 154 | 282 | **Excluída** | Insuficiente |

---

## Métricas finais (v4 — best_model)

| Cultura | Best | RMSE | R² | R² within (ridge) |
|---------|------|------|-----|-------------------|
| milho | xgboost | 9.601 | 0,881 | -0,073 |
| cana-de-açúcar | persistence | 75.173 | 0,978 | **+0,106** |
| soja | persistence | 12.728 | 0,961 | **+0,218** |
| café | ridge | 2.279 | 0,866 | -0,324 |

**Métrica principal para banca:** R² within (capacidade preditiva temporal intra-município).  
**Métrica operacional:** RMSE (seleção de best_model).

---

## Achados científicos

1. **R² pooled inflado** — captura escala cross-sectional (grande vs pequeno produtor), não dinâmica temporal.
2. **Features PAM agregam sinal** — `area_plantada_lag_1` e `area_colhida_lag_1` explicam variação within em cana/soja.
3. **Persistência é baseline forte** — achado válido, não falha do pipeline.
4. **XGBoost tuning essencial** — max_depth=2–5; milho único caso consistente de ganho vs LR.
5. **linear_within ≈ OLS** com `mun_baseline` — redundante; mantido como documentação teórica.
6. **Multi-step degrada** — soja +22%, cana +41%; previsões encadeadas exigem incerteza.

---

## Limitações para a banca

1. Cobertura soja restrita à sub-região produtora (73% menos teste que v2 temporal-only)
2. Café canephora: 154 linhas de treino — omitir da análise principal
3. R² within negativo em café e milho (melhorou, não positivo)
4. Ffill PAM (v4) não recuperou cobertura — lacunas estruturais nos dados
5. Single-step evaluation superestima performance operacional vs multi-step
6. `features_ml` (CP3) intencionalmente excluída — evita vazamento temporal

---

## Narrativa de defesa

> Demonstramos que modelos aparentemente excelentes (R² 0,97) mediam principalmente diferenças de escala entre municípios. Com métricas within-panel e features agronômicas do PAM, obtivemos evidência de predição temporal real em cana e soja. A persistência interanual permanece competitiva — consistente com séries agrícolas autocorrelacionadas. O pipeline é reproduzível, documentado em quatro versões arquivadas, e alimenta o CP6 (RAG) e CP8 (dashboard).

---

## ADRs e artefatos

| ADR | Tema |
|-----|------|
| [002](../decisions/002-panel-pooling-temporal-features.md) | Panel pooling + features temporais |
| [003](../decisions/003-xgboost-tuning-cp5.md) | Tuning XGBoost + métricas v2 |
| [004](../decisions/004-v3-exogenous-features.md) | Features PAM + linear_within |
| [005](../decisions/005-pam-forward-fill-cp5-v4.md) | ffill PAM + plots v4 |
| [006](../decisions/006-extend-period-to-2025.md) | Recorte 2000–2025; teste 2020–2025 |

| Versão | Análise | Resultados |
|--------|---------|------------|
| v1 | [analysis-v1.md](analysis-v1.md) | [results-v1/](results-v1/) |
| v2 | [analysis-v2.md](analysis-v2.md) | [results-v2/](results-v2/) |
| v3 | [analysis-v3.md](analysis-v3.md) | [results-v3/](results-v3/) |
| v4 | [analysis-v4.md](analysis-v4.md) | [results-v4/](results-v4/) |
| v5 | [analysis-v5.md](analysis-v5.md) | [results-v5/](results-v5/) |

---

## Pipeline

```bash
python -m db.loaders
python -m ml.prediction   # → report.json + plots/ + predicoes
```
