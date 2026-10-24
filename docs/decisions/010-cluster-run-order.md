# ADR 010: Execução vigente de clustering é a de maior id

## Status

Aceito

## Contexto

`Cluster.run_id` é um UUID4. Ordenar por esse valor escolhe a ordem lexicográfica, não a execução mais recente.

## Decisão

A execução vigente de uma cultura e algoritmo é a de maior `clusters.id`. A lista de execuções usa `max(id)` por `run_id`.

## Consequências

Duas execuções no banco passam a mostrar a inserida por último no mapa, mesmo quando o UUID da anterior ordena depois.

## Referências

- `app/queries/clusters.py`
- `tests/app/test_clusters.py`
