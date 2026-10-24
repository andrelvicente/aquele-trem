# ADR 011: Modelo reportado sai da janela 2018–2019

## Status

Aceito

## Contexto

O Ridge usava `TimeSeriesSplit` na ordem município–ano, então um fold podia treinar em um ano recente e validar em um ano anterior. O campo `best_model` escolhia o menor RMSE do teste 2020–2025. O `results-v5` foi gerado por esse protocolo e não é reescrito.

## Decisão

Cada fold do Ridge valida um ano estritamente posterior a todos os anos de treino daquele fold. O modelo reportado é o de menor `rmse_validacao`, medido em 2018–2019 com ajuste em `ano <= 2017`. O RMSE de teste não vota.

Na cadeia multi-step, área e rendimento da janela de teste ficam no último ano de treino (`ano <= 2019`). A produção prevista continua alimentando o lag seguinte. As duas RMSEs saem do inner join com as linhas do one-step.

## Consequências

Um relatório novo pode nomear outro modelo que o `results-v5`. Os dois protocolos permanecem comparáveis só com essa nota.

## Referências

- `ml/prediction/year_split.py`
- `ml/prediction/report.py`
- `docs/cp5-prediction/results-v5/report.json`
