# ADR 005: Forward-fill PAM para recuperação de cobertura (CP5 v4)

## Status

Aceito

## Contexto

A v3 do CP5 (`docs/cp5-prediction/results-v3/`) adicionou features exógenas PAM (`area_plantada_lag_1`, `area_colhida_lag_1`, `rendimento_medio_lag_1`) e obteve **R² within positivo** em cana (+0,11) e soja (+0,22). Porém, a exigência de PAM não nulo no ano anterior reduziu drasticamente a cobertura:

- Soja: 1.134 linhas de teste (v2: 4.243)
- Café canephora: 154 linhas de treino

Comparações de RMSE entre v2 e v3 não são diretas (subamostras diferentes).

## Decisão

1. **Forward-fill por série** `(municipio_id, cultura_id)` nas colunas PAM (`area_plantada`, `area_colhida`, `rendimento_medio`) **antes** de calcular lags, em `ml/prediction/features.py`:

   ```python
   for column in PAM_SOURCE_COLUMNS:
       frame[column] = grouped[column].transform(lambda s: s.ffill())
   ```

2. **Sem vazamento temporal:** ffill usa apenas observações passadas da mesma série; anos iniciais sem histórico PAM continuam excluídos.

3. **Diagnóstico de cobertura:** `coverage_by_cultura` no `report.json` para todas as culturas (raw vs feature rows, train/test).

4. **Visualizações:** scatter `y_true` vs `y_pred` e séries temporais em `results-v4/plots/`.

5. **Versão canônica:** v4 substitui v3 como referência final do CP5.

## Critérios de aceite

| Cultura | Meta teste | R² within (ridge) |
|---------|------------|-------------------|
| soja | ≥ 3.000 linhas | manter positivo |
| milho | ~4.200 | não degradar > 0,05 vs v3 |
| cana | ~3.500 | manter positivo |
| café canephora | documentar | fora do escopo principal |

Se ffill não atingir meta de soja, documentar em `analysis-v4.md` sem bloquear fechamento do CP5.

## Consequências

- Cobertura esperada próxima da v2 com features exógenas da v3
- Resultados arquivados em `docs/cp5-prediction/results-v4/`
- Análise comparativa em `docs/cp5-prediction/analysis-v4.md`
- Síntese TCC em `docs/cp5-prediction/analysis-final.md`

## Referências

- ADR v3: `docs/decisions/004-v3-exogenous-features.md`
- Análise v3: `docs/cp5-prediction/analysis-v3.md`
- Código: `ml/prediction/features.py`, `ml/prediction/diagnostics.py`
