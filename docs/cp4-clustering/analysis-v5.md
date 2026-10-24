# CP4 — Análise v5

**Run ID:** `bb80da1c-965e-4fa3-a3d3-7d16d298a1c9`
**Estado:** MG
**Linhas persistidas:** 6.868
**Estimador:** `estimator_sha256` `f44fd58338b6729416e0ba2964ce8621a135b5c3a44b709621969c8037eabb1a`

## Resumo executivo

A v5 reexecuta o clustering sobre `features_ml` já gravado, depois da recarga do PAM. As features não foram recalculadas. O k continua 2 em todas as culturas. O que esta versão acrescenta é o estimador persistido ao lado do relatório.

## Cobertura

| Cultura | Municípios usados | Descartados | k | Silhouette K-Means |
|---------|-------------------|-------------|---|--------------------|
| soja | 310 | 543 | 2 | 0,724 |
| milho | 850 | 3 | 2 | 0,708 |
| café | 742 | 111 | 2 | 0,568 |
| café arábica | 612 | 241 | 2 | 0,490 |
| café canephora | 88 | 765 | 2 | 0,811 |
| cana-de-açúcar | 832 | 21 | 2 | 0,767 |

## Métricas

O Silhouette e o k repetem a v4. A curva de inércia difere só em dígitos de ponto flutuante. DBSCAN permanece na mesma grade. Não houve nova escolha de k.

## Achados

- A recarga do PAM, sem recomputar `features_ml`, não move a partição.
- O arquivo `estimator.joblib` fica em `data/processed/clustering/` e fora do git. O hash acima é o desta execução.

## Limitações

- k e Silhouette são calculados na mesma matriz. O número é otimista e a partição continua descritiva. Esta execução não cria holdout nem troca o k.
- A identidade municipal é o par nome e UF, porque o extrato SIDRA 5457 não traz código de município.
- Soja segue com descarte alto (543 de 853). Café canephora segue com 88 municípios.

## Artefatos

- [results-v5/report.json](results-v5/report.json) | [results-v5/plots/](results-v5/plots/)
- Saída anterior preservada: [results-v4/report.json](results-v4/report.json) | [analysis-v4.md](analysis-v4.md)
- Leitura da partição: [analysis-v3.md](analysis-v3.md)
