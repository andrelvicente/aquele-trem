# ADR 009: Sentinela ausente é NULL

## Status

Aceito

## Contexto

Os tokens IBGE `".."` e `"..."` viravam `NaN` de ponto flutuante. No PostgreSQL, `NUMERIC` `NaN` não é `NULL`: `IS NULL` não o encontra e `SUM`/`AVG` contaminam.

## Decisão

`"-"` continua `0.0`. `".."` e `"..."` viram `None` no transformador. O loader grava `None` quando `pd.isna`, para a coluna nascer `NULL`.

A segunda carga da mesma chave `(municipio, cultura, ano)` atualiza as cinco medidas. O seed de cultura atualiza `nome_display` no conflito de `slug`.

## Consequências

Uma carga nova não grava `NaN`. Uma recarga substitui o valor antigo e o nome de exibição, sem duplicar a linha.

## Referências

- `etl/transformers/sentinels.py`
- `db/loaders/pam.py`
- `tests/etl/test_sentinels.py`
- `tests/db/test_loaders.py`
