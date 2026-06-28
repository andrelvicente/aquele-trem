# Convenções de Documentação

Regras para documentar descobertas, experimentos e decisões no projeto Aquele Trem.

## Quando documentar

Documente **sempre** que:

1. Executar um pipeline de ML (clustering, predição, RAG)
2. Alterar uma fórmula de feature ou hiperparâmetro
3. Identificar um problema metodológico ou limitação nos dados
4. Comparar versões de um experimento (v1 vs v2)
5. Tomar uma decisão que afete resultados reproduzíveis

## Estrutura por checkpoint

```
docs/cp{N}-{nome}/
├── README.md              # Metodologia, escopo, pré-requisitos
├── analysis-v{N}.md       # Análise crítica dos resultados da versão N
├── results-v{N}/
│   ├── report.json        # Relatório numérico imutável
│   └── plots/             # Visualizações HTML (PCA, t-SNE, etc.)
└── (opcional) comparison-v{N}-v{N+1}.md
```

## ADRs (decisions/)

Para mudanças de fórmula ou algoritmo, criar `docs/decisions/NNN-titulo-curto.md`:

```markdown
# ADR NNN: Título

## Status
Aceito | Proposto | Substituído por ADR MMM

## Contexto
Por que a mudança foi necessária.

## Decisão
O que foi alterado.

## Consequências
Impacto em features, métricas, reprodutibilidade.
```

## Formato de análise crítica

Toda `analysis-v{N}.md` deve conter:

1. **Resumo executivo** — 3–5 frases
2. **Dados e cobertura** — municípios usados/descartados por cultura
3. **Métricas** — tabela K-Means vs DBSCAN (Silhouette, Davies-Bouldin, Calinski-Harabasz)
4. **Achados** — o que funcionou e o que não funcionou
5. **Limitações** — viés, multicolinearidade, amostra pequena
6. **Recomendações** — próximos passos metodológicos
7. **Artefatos** — links para `results-v{N}/report.json` e `plots/`

## Versionamento de resultados

| Local | Conteúdo | Git |
|-------|----------|-----|
| `data/processed/{area}/` | Última execução (ativo) | **Não** — `data/processed/clustering/` está no `.gitignore` |
| `docs/**/results-v{N}/` | Snapshot imutável | **Sim** (JSON + HTML) |

Antes de re-executar um pipeline após mudanças de código, **arquivar** a versão atual em `docs/`.

## Transcrição para o TCC

Ao redigir capítulos do documento final:

- Copiar tabelas de métricas de `report.json` ou `analysis-v*.md`
- Referenciar figuras em `plots/` com legenda e interpretação agronômica
- Citar ADRs para justificar escolhas metodológicas
- Mencionar limitações explicitamente (cobertura, k=2, multicolinearidade)
