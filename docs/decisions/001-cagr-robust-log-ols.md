# ADR 001: CAGR via regressão log-linear (OLS)

## Status

Aceito (substitui fórmula ponto-a-ponto da v1)

## Contexto

Na análise crítica do clustering CP4 (v1), identificou-se que o CAGR calculado como `(V_último / V_primeiro)^(1/Δanos) − 1` é sensível a outliers no primeiro ou último ano da série (ex.: safra atípica, início ou fim de cultivo no município).

## Decisão

Substituir `compute_cagr()` em `ml/features/compute.py` por regressão OLS log-linear sobre **todos** os anos com produção positiva:

```
log(produção) = α + β · (ano − ano_mínimo)
CAGR = exp(β) − 1
```

Implementação: `np.polyfit(years_centered, np.log(values), 1)` com `years_centered = year - year.min()`.

## Consequências

- **Reprocessamento obrigatório:** `python -m ml.features` antes de `python -m ml.clustering`
- Valores de `cagr` em `features_ml` mudam; clusters v2 não são diretamente comparáveis aos de v1 sem análise
- Séries com crescimento geométrico perfeito mantêm CAGR equivalente (~21% no caso de teste 100→121→146.41)
- Séries com ruído intermediário passam a ter taxa de crescimento mais estável
- Resultados v1 preservados em `docs/cp4-clustering/results-v1/` para comparação

## Referências

- Análise v1: [../cp4-clustering/analysis-v1.md](../cp4-clustering/analysis-v1.md)
- Código: `ml/features/compute.py`
