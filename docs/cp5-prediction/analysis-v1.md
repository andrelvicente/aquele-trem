# CP5 — Análise Crítica dos Resultados v1

**Run ID:** `a1256e26-25bc-4801-9b53-bb060f8c83d8`  
**Estado:** MG | **Linhas persistidas:** 76.374  
**Artefatos:** [results-v1/report.json](results-v1/report.json)

## Resumo executivo

A primeira execução do CP5 (v1) produziu R² aparentemente elevados (0,87–0,98) para Regressão Linear em 5 das 6 culturas, mas a análise crítica revelou **problemas metodológicos e de generalização** que comprometem a interpretação ingênua desses números. O XGBoost, configurado com `max_depth=6` fixo e sem early stopping, **perdeu sistematicamente** para Regressão Linear e, em soja e cana-de-açúcar, foi **2–3× pior** que a baseline de persistência (`ŷ = y(t−1)`). Café canephora teve a baseline naive como melhor modelo.

---

## Cobertura treino/teste

| Cultura | Treino (≤2019) | Teste (2020–2024) | Inversão treino < teste |
|---------|----------------|-------------------|-------------------------|
| café | 12.650 | 4.243 | Não |
| café arábica | 2.526 | 4.243 | **Sim** |
| café canephora | 2.526 | 4.243 | **Sim** |
| cana-de-açúcar | 12.650 | 4.243 | Não |
| milho | 12.650 | 4.243 | Não |
| soja | 12.650 | 4.243 | Não |

**Interpretação:** café arábica e canephora apresentam treino com menos linhas que teste. Isso ocorre porque, embora existam registros brutos para todos os anos, a `quantidade_produzida` é nula ou insuficiente para gerar lags completos antes de ~2017 — apenas 3 anos de treino com features válidas (2017–2019) vs 5 anos de teste.

---

## Métricas v1 (R² pooled — inflado)

| Cultura | Melhor modelo | R² LR | R² XGB | R² Pers. | RMSE LR | RMSE XGB | RMSE Pers. |
|---------|---------------|-------|--------|----------|---------|----------|------------|
| café | linear_regression | 0,870 | 0,824 | 0,792 | 1.835 | 2.131 | 2.320 |
| café arábica | linear_regression | 0,870 | 0,842 | 0,791 | 1.828 | 2.014 | 2.317 |
| café canephora | **persistence** | 0,899 | 0,746 | **0,913** | 89,8 | 142,7 | **83,4** |
| cana-de-açúcar | linear_regression | **0,982** | 0,839 | 0,981 | 67.449 | 200.252 | 68.848 |
| milho | linear_regression | 0,871 | 0,820 | 0,847 | 10.208 | 12.063 | 11.132 |
| soja | linear_regression | **0,976** | 0,836 | 0,972 | 6.126 | 15.880 | 6.598 |

---

## Achado 1: XGBoost pior que baseline naive

| Cultura | RMSE XGB / RMSE Persistence | Impacto |
|---------|------------------------------|---------|
| cana-de-açúcar | **2,91×** | Overfitting severo |
| soja | **2,41×** | Overfitting severo |
| milho | 1,08× | Marginalmente pior |
| café canephora | 1,71× | Modelo inútil |

**Causa:** `max_depth=6` com apenas 6 features e 12.650 linhas de treino — árvores profundas memorizam padrões município-específicos que não generalizam para 2020–2024.

---

## Achado 2: R² pooled inflado pelo efeito cross-sectional

R² de 0,97–0,98 para soja e cana captura principalmente a variância **entre municípios** (grande vs pequeno produtor), não a capacidade de prever a **dinâmica temporal** dentro de cada município. A métrica R² within (implementada na v2) corrige esse viés.

---

## Achado 3: Persistência domina café canephora

Para café canephora, `ŷ(t) = y(t−1)` supera ambos os modelos treinados. A série é altamente autocorrelacionada e os lags adicionais não agregam valor preditivo.

---

## Achado 4: Avaliação oracle (single-step)

O teste usa valores **reais** de `lag_1` (produção do ano anterior observada). Em previsão real multi-step (encadeada), o erro acumula — demonstrado na v2 com degradação de 5–61% no RMSE.

---

## Limitações para a banca

1. R² pooled não reflete capacidade preditiva temporal real
2. XGBoost sem tuning não é defensável como "modelo primário"
3. Café arábica/canephora: treino insuficiente (3 anos com features)
4. Features exclusivamente temporais — sem área plantada ou produtividade
5. Single-step evaluation superestima performance operacional

---

## Ações derivadas (implementadas na v2)

| Prioridade | Ação | Status v2 |
|------------|------|-----------|
| Alta | R² within-municipality | Implementado |
| Alta | XGBoost tuning (max_depth 2–4 + early stopping) | Implementado |
| Alta | Diagnóstico inversão treino/teste café | Implementado |
| Média | Importância de features | Implementado |
| Média | MAE relativo | Implementado |
| Baixa | Ridge como alternativa ao OLS | Implementado |
| Baixa | Simulação multi-step | Implementado |

---

## Artefatos

- Relatório: [results-v1/report.json](results-v1/report.json)
- ADR panel pooling: [../decisions/002-panel-pooling-temporal-features.md](../decisions/002-panel-pooling-temporal-features.md)
- Análise comparativa: [analysis-v2.md](analysis-v2.md)
