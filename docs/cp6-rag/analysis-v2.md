# CP6 — Análise v2

**Data:** 23 de outubro de 2026  
**Período dos documentos:** produção observada até 2025; previsão citada para 2025 (`FORECAST_YEAR`)  
**Pré-requisitos:** clustering `c9f749bf-5f58-4222-8e5a-600b83aae5b9`, predição `b024f12c-b0eb-4299-b9bb-32a18be6459e`

## Resumo executivo

Os documentos analíticos foram regenerados depois da inclusão de 2025. A execução gerou **3.498** documentos para MG (0 pares ignorados por produção nula) e gravou o texto em `documentos_rag`. Os vetores desta execução são **placeholders zerados**: não havia `OPENAI_API_KEY` no ambiente, então o pipeline rodou com `--skip-embed`. A busca semântica do chat não está válida até uma nova ingestão com a chave de embedding.

## Cobertura

| Métrica | Valor |
|---------|-------|
| Documentos gerados | 3.498 |
| Documentos persistidos | 3.498 |
| Pares ignorados | 0 |
| Ano da previsão no texto | 2025 (XGBoost, quando houver linha nesse ano) |
| Embedding | `text-embedding-3-small` previsto; vetor efetivo = zeros |

## O que muda em relação à v1

- O período narrado usa `ano_min`–`ano_max` da série, que agora pode terminar em 2025.
- A frase de previsão aponta para 2025, não mais para 2024.
- Clusters e features refletem a v3 do CP4 (janela 2000–2025).

## Limitação

Reexecutar quando a chave existir:

```bash
python -m rag.pipeline
```

Sem isso, o chat recupera vizinhos de vetores nulos e as citações não têm significado semântico.

## Artefatos

- Relatório ativo: `data/processed/rag/report.json` (não versionado)
- v1: [analysis-v1.md](analysis-v1.md)
- ADR do recorte: [../decisions/006-extend-period-to-2025.md](../decisions/006-extend-period-to-2025.md)
