# CP6 — Análise v1

## Resumo executivo

Primeira implementação do pipeline RAG: documentos analíticos por (município, cultura) em MG, embeddings OpenAI, persistência pgvector e consulta via LlamaIndex com citações.

## Cobertura

| Métrica | Valor esperado |
|---------|----------------|
| Municípios MG | ~853 |
| Culturas | 6 |
| Pares máximos | ~5.118 |
| Pares com produção > 0 | A confirmar após `python -m rag.pipeline` |
| Pares ignorados | Sem produção positiva em nenhum ano |

Campos do documento analítico:

- Produção média e período com dados
- CAGR (tendência)
- Estabilidade (CV → estável / moderada / volátil)
- Cluster K-Means (último run)
- Previsão XGBoost 2024 (último run)

## Configuração de modelos

| Papel | Modelo padrão | Provider |
|-------|---------------|----------|
| Embedding | `text-embedding-3-small` (1536) | OpenAI (fixo) |
| Geração | `gpt-4o-mini` ou `gemini-1.5-flash` | `LLM_PROVIDER` |

Estimativa de custo de embedding (ordem de grandeza):

- ~5.000 documentos × ~200 tokens ≈ 1M tokens
- `text-embedding-3-small`: ~USD 0,02 por 1M tokens (verificar tarifa vigente)

## Perguntas de referência (DoD)

| Pergunta | Critério de sucesso |
|----------|---------------------|
| Qual a tendência da soja em Uberlândia? | Menciona CAGR e município; cita fonte |
| Em qual cluster está Patrocínio para café arábica? | Nome do cluster correto |
| Qual a previsão de milho para 2024 em uma cidade? | Valor ou indicação n/d coerente |
| Compare estabilidade de produção entre municípios | Usa CV/estabilidade do contexto |

> Executar avaliação manual após ingestão e registrar resultados abaixo.

## Resultados da avaliação

_Pendente — preencher após primeira execução completa do pipeline._

## Limitações (defesa TCC)

1. Escopo geográfico: documentos apenas para MG (alinhado a CP4/CP5)
2. Embedding fixo OpenAI — troca de dimensão exigiria nova migração
3. Um documento por par (município, cultura) — sem chunking fino de séries temporais
4. Previsão citada: modelo XGBoost, ano 2024, último `run_id`
5. Qualidade depende de CP3–CP5 executados previamente

## Artefatos

- Pipeline: `python -m rag.pipeline`
- Relatório: `data/processed/rag/report.json`
- Testes: `pytest tests/rag/`
