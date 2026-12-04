# CP6 — Análise v3: RAG híbrido (23 de outubro de 2026)

## 1. Resumo executivo

O chat deixa de responder só com um documento por par município–cultura. A pergunta passa por um parser determinístico. Quando a intenção é numérica, uma ferramenta SQL parametrizada devolve o valor e um texto em português; o LLM, se houver chave, só narra esses fatos e a narrativa é descartada se introduzir número ou município que não está no resultado. Glossário e perguntas sem ferramenta usam busca lexical e vetorial fundidas por RRF.

A reingestão de 23 de outubro de 2026 gravou 6.002 documentos de Minas Gerais, todos com embedding `text-embedding-3-small`. Nenhum embedding ficou nulo.

## 2. Cobertura

Recorte: Minas Gerais, 2000–2025, seis culturas do PAM (soja, milho, cana-de-açúcar, café total, arábica e canephora). Há 853 × 6 = 5.118 pares. Todos viraram documento.

| Tipo | Documentos | O que cobre |
|------|------------|-------------|
| `par` | 3.498 | Par com produção positiva em ao menos um ano |
| `par_sem_producao` | 1.620 | Par sem produção positiva |
| `municipio` | 851 | Município com ao menos uma cultura produtiva |
| `cultura_mg` | 6 | Total estadual de cada cultura |
| `cluster` | 12 | Perfil de cada cluster K-Means da execução mais recente |
| `glossario` | 15 | Notas de método (CAGR, CV, modelos, café, escopo) |
| **Total** | **6.002** | Soma igual à contagem em `documentos_rag` |

Dos 1.620 pares sem produção positiva, 605 têm só anos com valor zero e 1.015 misturam zero e dado não disponível. Nenhum par é só nulo. No conjunto, são 29.808 anos com zero e 12.312 anos com valor nulo. Dois municípios de MG não têm produção positiva em nenhuma das seis culturas, por isso há 851 documentos municipais e não 853.

Estimativa de tokens enviada à API de embedding: 1.003.969. Modelo: `text-embedding-3-small`. Lote: 100.

## 3. Métricas

Avaliação em `docs/cp6-rag/results-v3/eval_report.json`, golden set de 291 perguntas (23 de outubro de 2026).

| Métrica | n | Resultado |
|---------|---|-----------|
| Acurácia de intenção | 291 | 1,00 |
| F1 de entidades | 291 | 1,00 |
| Acurácia de variável | 291 | 1,00 |
| Acurácia de período | 291 | 1,00 |
| Ferramenta vs SQL | 129 | 1,00 |
| Ferramenta vs parquet PAM | 26 | 1,00 |
| hit@5 (perguntas de glossário) | 10 | 1,00 |
| Fidelidade numérica ponta a ponta | 40 | 1,00 |
| Narrativas revertidas ao render | 40 | 0 |
| Latência p50 | 40 | 959 ms |
| Latência p95 | 40 | 1.214 ms |

O modelo da amostra ponta a ponta foi `gpt-4o-mini`. A latência registrada no JSON é 958,9 ms (p50) e 1.214,1 ms (p95).

## 4. Achados

- O ranking e o total estadual só fecham com o PAM quando a agregação exclui `NULL` e o `NaN` numérico do PostgreSQL. Sem esse filtro, a ordenação e a soma deixam de ser utilizáveis.
- "Café" sem variante permanece o slug `cafe` nas ferramentas. A expansão para arábica e canephora existe só no filtro da busca vetorial.
- A busca de glossário, restrita a `doc_tipo = glossario`, colocou um documento de glossário no top 5 das 10 perguntas desse tipo.
- Nas 40 perguntas numéricas da amostra, a resposta final não trouxe número nem município fora do `ToolResult`. Nenhuma precisou cair no render por falha do verificador.

## 5. Limitações

- O número de 2025 é backtest one-step com lags observados e treino até 2019 (ADR 006). Não é projeção para 2026 ou depois. Essas perguntas são recusadas.
- Café total já é arábica mais canephora. Somar os três conta a produção duas vezes.
- O CAGR de `features_ml` é log-OLS robusto (ADR 001). O CAGR da ferramenta de variação é geométrico entre dois anos. Os textos e a nota da ferramenta declaram a diferença.
- O gabarito SQL do golden set foi escrito neste repositório. O subconjunto de 26 itens também foi conferido no parquet derivado do CSV do PAM, o que reduz, sem eliminar, a circularidade.
- A narrativa do LLM não é determinística. O verificador limita o dano, mas não torna a frase estável entre chamadas.
- A consulta do chat é só Minas Gerais. O banco continua com o Sudeste.
- hit@5 foi medido nas 10 perguntas de glossário do golden set, não em todo o conjunto de 291.

## 6. Recomendações

- Manter o render determinístico como resposta mínima e a narrativa como camada opcional.
- Ao reclusterizar ou reprever, rodar de novo `python -m rag.pipeline`: o loader apaga a chave natural que saiu do lote.
- Não tratar o hit@5 do glossário como evidência de recuperação para ranking ou comparação; esses casos vão à ferramenta SQL.

## 7. Artefatos

- [results-v3/report.json](results-v3/report.json)
- [results-v3/eval_report.json](results-v3/eval_report.json)
- [results-v3/baseline_v2.md](results-v3/baseline_v2.md) — linha de base vetorial anterior a este desenho
- ADR 007 e ADR 008 em `docs/decisions/`
