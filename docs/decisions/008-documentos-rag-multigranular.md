# ADR 008: Documentos RAG multigranulares

## Status

Aceito

## Contexto

`documentos_rag` nasceu com `UNIQUE (municipio_id, cultura_id)` e as duas chaves estrangeiras obrigatórias. Isso impede documento de município (sem cultura), de cultura no estado (sem município), de cluster e de glossário. Também impede guardar, ao mesmo tempo, o texto do par produtivo e o texto do par sem produção.

## Decisão

1. Chave natural `(doc_tipo, chave)`, migração `0003`.
2. `municipio_id` e `cultura_id` passam a ser anuláveis.
3. Índice único parcial `(municipio_id, cultura_id) WHERE` ambas não são nulas: no máximo um documento por par, seja `par` ou `par_sem_producao`.
4. Chaves:
   - `par` e `par_sem_producao`: `par:{municipio_id}:{cultura_id}`
   - `municipio`: `municipio:{municipio_id}`
   - `cultura_mg`: `cultura_mg:{slug}`
   - `cluster`: `cluster:{algoritmo}:{cultura_slug}:{cluster_id}`
   - `glossario`: `glossario:{termo}`
5. `conteudo_tsv` é `tsvector` gerado com a configuração `portuguese`, com índice GIN. O ORM não mapeia a coluna.
6. O loader apaga, antes do upsert, as chaves daquele `doc_tipo` que não vieram no lote (`delete_stale`) e qualquer linha `par`/`par_sem_producao` com a mesma chave. Assim um par que passa a ter produção não viola o índice parcial.

## Consequências

- O downgrade apaga linhas com FK nula e restaura `uq_documentos_rag_municipio_cultura`. O índice HNSW não é alterado.
- Reingestões parciais (`--types`) só limpam os tipos presentes no lote.
- A busca lexical usa `conteudo_tsv` e convive com o canal vetorial (ADR 007).

## Referências

- Migração: `alembic/versions/0003_documentos_rag_multigranular.py`
- Código: `db/models/documento_rag.py`, `rag/store/loader.py`
