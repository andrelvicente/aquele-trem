# ADR 007: RAG híbrido com ferramentas SQL parametrizadas

## Status

Aceito

## Contexto

O chat do CP6 recuperava um documento por par município–cultura e pedia ao LLM que lesse o trecho. Perguntas numéricas (ranking, total, variação, participação) não cabem nesse texto: o modelo inventava grandezas ou recusava a resposta mesmo quando a tabela `producao_agricola` tinha o valor. Text-to-SQL livre transferiria o mesmo risco para a geração da consulta.

A fonte continua sendo só o PAM SIDRA 5457. O banco guarda o Sudeste; a pergunta do chat é só Minas Gerais.

## Decisão

1. Um parser determinístico produz `QueryIntent`. O LLM não escreve SQL.
2. Cada intenção numérica chama uma função tipada em `rag/tools/`. Os filtros (estado, cultura, ano, variável) são parâmetros, não texto concatenado.
3. Todo número exibido sai de um `ToolResult`. O LLM, quando há chave, só narra a seção FATOS. Um verificador compara os números da narrativa com o `ToolResult`; se divergirem, a resposta volta ao render determinístico.
4. "Café" sem variante é o slug `cafe` (total). Ranking, soma e comparação não expandem para arábica e canephora, porque o total já é a soma das duas. A expansão para os três slugs vale só no filtro vetorial.
5. A recuperação de glossário, perfil e perguntas sem ferramenta funde busca lexical e vetorial por RRF (`RAG_CANDIDATES`, `RAG_RRF_K`). Não há reranker neural.
6. Perguntas sobre 2026 em diante são recusadas. A previsão disponível é o backtest de 2025 (ADR 006).

## Consequências

- O chat responde produção, série, variação, ranking, comparação, total, participação, cluster, cobertura e backtest sem chave de LLM.
- O CAGR da ferramenta é geométrico entre dois anos e não é o `features_ml.cagr` (log-OLS, ADR 001). A nota da ferramenta declara essa diferença.
- Glossário e "por que esse perfil" continuam dependendo dos documentos e, para a narrativa, de uma chave de LLM.

## Referências

- Código: `rag/query/intent.py`, `rag/query/router.py`, `rag/tools/`, `rag/answer/`
- ADR 001, ADR 006, ADR 008
