# CP4 — Análise Crítica dos Resultados v3

**Run ID:** `c9f749bf-5f58-4222-8e5a-600b83aae5b9`  
**Estado:** MG | **Linhas persistidas:** 6.868  
**Período das features:** 2000–2025 (ADR 006)  
**Artefatos:** [results-v3/report.json](results-v3/report.json) | [results-v3/plots/](results-v3/plots/)

## Resumo executivo

A v3 reexecuta o clustering da v2 depois de incluir 2025 nas médias, no CAGR, na volatilidade e no CV. O desenho dos algoritmos não mudou. A partição continua binária (k = 2 em todas as culturas) e os nomes automáticos seguem o eixo escala/produtividade. A cobertura quase não se move, exceto soja (307 → 310 municípios) e café canephora (86 → 88). O Silhouette do K-Means do canephora sobe de 0,590 para 0,811 com apenas dois municípios a mais: a métrica dessa cultura é instável e não deve ser lida como ganho agronômico.

## Cobertura de municípios

MG tem 853 municípios.

| Cultura | Usados v3 | Descartados | % cobertura | v2 usados | `coverage_warning` |
|---------|-----------|-------------|-------------|-----------|-------------------|
| milho | 850 | 3 | 99,6% | 850 | false |
| cana_de_acucar | 832 | 21 | 97,5% | 832 | false |
| cafe | 742 | 111 | 87,0% | 742 | false |
| cafe_arabica | 612 | 241 | 71,7% | 612 | false |
| soja | 310 | 543 | 36,3% | 307 | true |
| cafe_canephora | 88 | 765 | 10,3% | 86 | true |

Soja e café canephora continuam sem representar o estado inteiro. Incluir 2025 não corrige a concentração geográfica da soja nem a presença residual do canephora em MG.

## Diagnóstico PCA

| Cultura | PC1 | PC2 | `multicollinearity_warning` |
|---------|-----|-----|-----------------------------|
| soja | 59,1% | 22,8% | false |
| milho | 58,7% | 22,7% | false |
| cafe | 56,8% | 21,3% | false |
| cafe_arabica | 56,7% | 23,7% | false |
| cafe_canephora | 55,9% | 20,3% | false |
| cana_de_acucar | 55,9% | 22,0% | false |

Nenhuma cultura passa de 60% em PC1. O primeiro componente segue associado a escala (`area_media`, `valor_medio`, `volatilidade`).

## Métricas

| Cultura | k | Silhouette K-Means | v2 | Davies-Bouldin | Calinski-Harabasz | Silhouette DBSCAN | v2 DBSCAN |
|---------|---|--------------------|----|----------------|-------------------|-------------------|-----------|
| cana_de_acucar | 2 | 0,767 | 0,749 | 0,620 | 478,1 | 0,777 | 0,775 |
| soja | 2 | 0,724 | 0,699 | 0,620 | 160,3 | 0,700 | 0,699 |
| milho | 2 | 0,708 | 0,708 | 0,689 | 448,2 | 0,747 | 0,723 |
| cafe_canephora | 2 | 0,811 | 0,590 | 0,123 | 49,4 | 0,470 | 0,499 |
| cafe | 2 | 0,568 | 0,581 | 0,750 | 373,9 | 0,702 | 0,701 |
| cafe_arabica | 2 | 0,490 | 0,484 | 0,834 | 291,7 | 0,655 | 0,650 |

`silhouette_plateau` permanece `[2]` em todas as culturas. Os nomes automáticos continuam "Baixa escala / Baixa produtividade" e "Alta escala / Alta produtividade" (cana inverte a ordem das palavras, com o mesmo sentido).

## Achados

- O ano extra não quebra a estrutura binária da v2.
- DBSCAN ainda supera o K-Means em Silhouette em cinco culturas. A exceção é o café canephora, em que o K-Means dispara e o DBSCAN cai (0,499 → 0,470).
- Milho é o caso mais estável: cobertura e Silhouette do K-Means idênticos à v2 (0,708).

## Limitações

- Café canephora tem 88 municípios. Um salto de Silhouette de 0,22 com dois municípios a mais é sensibilidade amostral, não evidência de um perfil novo.
- Soja segue com `coverage_warning` (63,7% descartados).
- Features agregadas até 2025 misturam o ano novo com toda a história; um choque em 2025 altera CAGR e CV de todos os pares, não só o último ponto.
- v1 e v2 permanecem arquivadas e não são substituídas por esta execução.
- O k e o Silhouette saem da mesma matriz. A partição é descritiva. Esta análise não escolhe outro k.
- A identidade municipal é o par nome e UF. O extrato SIDRA 5457 não traz código de município: a primeira coluna é `Brasil, Grande Região e Município`.

## Artefatos

- v3: [results-v3/report.json](results-v3/report.json) | [results-v3/plots/](results-v3/plots/)
- v2: [results-v2/report.json](results-v2/report.json) | [analysis-v2.md](analysis-v2.md)
- ADR do recorte: [../decisions/006-extend-period-to-2025.md](../decisions/006-extend-period-to-2025.md)
