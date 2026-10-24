# ADR 009: Sentinela ausente é NULL

## Status

Aceito

## Contexto

Os tokens IBGE `".."` e `"..."` viravam `NaN` de ponto flutuante. No PostgreSQL, `NUMERIC` `NaN` não é `NULL`: `IS NULL` não o encontra e `SUM`/`AVG` contaminam.

## Decisão

`"-"` continua `0.0`. `".."` e `"..."` viram `None` no transformador. O loader grava `None` quando `pd.isna`, para a coluna nascer `NULL`.

## Consequências

Uma carga nova não grava `NaN`. Linhas já gravadas só mudam numa recarga com upsert (passo seguinte deste ADR).

## Referências

- `etl/transformers/sentinels.py`
- `db/loaders/pam.py`
- `tests/etl/test_sentinels.py`
- `tests/db/test_loaders.py`
