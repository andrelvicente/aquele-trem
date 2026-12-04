# CP5 — Análise v6

**Run ID:** `d40ad180-f683-4b61-b186-036987aa9bd2`
**Gerado em:** 2026-10-24
**Estado:** MG
**Linhas persistidas:** 84.255
**Estimador:** `estimator_sha256` `ea1f900bc68ebbfe23d97e1d845aee5a3c1defcf736d21735e4f088658136eed`
**ADR:** [../decisions/011-prediction-selection-protocol.md](../decisions/011-prediction-selection-protocol.md)

## Resumo executivo

A v6 é a primeira execução em que o modelo reportado sai do RMSE de 2018–2019, com ajuste em `ano <= 2017`, e em que as duas RMSEs da cadeia usam as mesmas linhas do one-step. A v5 não foi reescrita: nela o `best_model` era o menor RMSE de teste. Soja passa de persistência para Ridge, milho de XGBoost para persistência e cana-de-açúcar de persistência para regressão linear. Café total, arábica e canephora mantêm o rótulo da v5.

## Cobertura

| Cultura | Treino | Teste | Modelo reportado |
|---------|--------|-------|------------------|
| soja | 2.285 | 1.373 | ridge |
| milho | 12.556 | 5.057 | persistence |
| café | 8.887 | 3.040 | ridge |
| café arábica | 1.366 | 2.844 | xgboost |
| café canephora | 154 | 333 | persistence |
| cana-de-açúcar | 10.942 | 4.204 | linear_regression |

Café arábica e canephora continuam com menos linhas de treino do que de teste. O Ridge dessa série curta usa menos folds do que os três pedidos, e cada ano de validação segue posterior ao treino do fold.

## Métricas do modelo reportado

| Cultura | Modelo | RMSE validação 2018–2019 | RMSE teste 2020–2025 | Linhas da cadeia | Razão cadeia/one-step |
|---------|--------|--------------------------|----------------------|------------------|------------------------|
| soja | ridge | 8.975,92 | 15.066,39 | 1.373 | 1,74 |
| milho | persistence | 7.712,64 | 10.712,13 | 5.057 | 1,18 |
| café | ridge | 1.375,99 | 2.295,49 | 3.040 | 0,95 |
| café arábica | xgboost | 1.798,46 | 2.363,50 | 2.844 | 0,89 |
| café canephora | persistence | 214,15 | 354,10 | 333 | 0,95 |
| cana-de-açúcar | linear_regression | 72.770,02 | 74.526,70 | 4.204 | 1,74 |

O número de linhas da cadeia é o do teste one-step em todas as culturas. Na v5, soja tinha 1.403 linhas encadeadas contra 1.373 pontuadas.

## Achados

- O RMSE de teste não escolhe o rótulo. Na soja, o Ridge reportado tem teste 15.066, acima da persistência da v5 (14.024).
- Área e rendimento da cadeia ficam em 2019. A produção prevista continua alimentando o lag seguinte.
- O binário `estimator.joblib` fica em `data/processed/prediction/` e fora do git. O hash acima identifica o arquivo desta execução.

## Limitações

- Café arábica e canephora seguem com histórico curto. O rótulo deles não sustenta uma conclusão agronômica forte.
- A cadeia não prevê área nem rendimento. Congelar o último ano de treino evita usar o PAM observado de 2020 em diante; também impede que a cadeia represente mudança de área dentro do teste.
- A v5 responde a outra pergunta (menor erro no teste). Os dois relatórios não se substituem.

## Artefatos

- [results-v6/report.json](results-v6/report.json)
- [results-v6/plots/](results-v6/plots/)
- Protocolo anterior: [results-v5/report.json](results-v5/report.json) | [analysis-v5.md](analysis-v5.md)
