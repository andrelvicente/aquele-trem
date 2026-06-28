# CP4 — Análise Crítica dos Resultados v1

**Run ID:** `ff585ed7-9918-4bfa-afa7-7aa1c5b9b694`  
**Estado:** MG | **Linhas persistidas:** 6.858  
**Artefatos:** [results-v1/report.json](results-v1/report.json) | [results-v1/plots/](results-v1/plots/)

## Resumo executivo

O clustering v1 produziu partições estatisticamente coerentes (Silhouette 0.48–0.75), mas **metodologicamente pobres para análise agronômica**: K-Means selecionou k=2 em todas as 6 culturas, gerando apenas perfis "baixa escala / baixa produtividade" vs "alta escala / alta produtividade". DBSCAN superou K-Means na maioria das culturas. Café canephora e soja apresentam cobertura insuficiente para generalizações estaduais.

---

## Cobertura de municípios

| Cultura | Usados | Descartados | % descartado | Confiabilidade |
|---------|--------|-------------|--------------|----------------|
| milho | 850 | 3 | 0,4% | Alta |
| cana_de_acucar | 832 | 21 | 2,5% | Alta |
| cafe | 742 | 111 | 13,0% | Média |
| cafe_arabica | 612 | 241 | 28,3% | Média-baixa |
| soja | 307 | 546 | **64,0%** | Média (sub-região) |
| cafe_canephora | 86 | 767 | **90,0%** | **Baixa** |

**Interpretação:** Soja representa a sub-região sojeira de MG (Triângulo Mineiro / Alto Paranaíba), não o estado inteiro. Café canephora tem cobertura mineira naturalmente rala (cultivo concentrado no ES).

---

## Métricas K-Means vs DBSCAN (v1)

| Cultura | K | Silh. KM | DB KM | Silh. DB | DB DB | Ruído DB |
|---------|---|----------|-------|----------|-------|----------|
| cana_de_acucar | 2 | 0,748 | 0,681 | **0,775** | **0,251** | 1,0% |
| milho | 2 | 0,706 | 0,705 | **0,724** | **0,269** | 1,8% |
| soja | 2 | 0,699 | 0,674 | 0,699 | 0,328 | 2,0% |
| cafe | 2 | 0,581 | 0,731 | **0,701** | **0,308** | 0,8% |
| cafe_canephora | 2 | 0,587 | 0,830 | 0,552 | 0,414 | **24,4%** |
| cafe_arabica | 2 | 0,482 | 0,850 | **0,649** | **0,384** | 1,0% |

DBSCAN consistentemente melhor em Silhouette e Davies-Bouldin, exceto café canephora (ruído excessivo).

---

## Achado 1: k=2 universal

K-Means escolheu k=2 para **todas** as culturas. Curvas de Silhouette caem abruptamente de k=2 para k=3 na maioria dos casos (ex.: cana 0,748→0,416; milho 0,706→0,352).

**Causa provável:** multicolinearidade entre `area_media`, `valor_medio` e `volatilidade` — três proxies de escala de produção. O espaço de features é dominado por um eixo "grande vs pequeno produtor".

**Exceção — soja:** Silhouette permanece relativamente estável de k=5 (0,483) a k=7 (0,486), sugerindo estrutura multidimensional real na sub-região sojeira.

---

## Achado 2: Nomes tautológicos

Todos os clusters receberam nomes do tipo:
- "Baixa escala / Baixa produtividade"
- "Alta escala / Alta produtividade"

Não há granularidade para perfis como "alta produtividade, baixa escala" ou "alta volatilidade, alta produtividade". Isso só emerge com k≥3.

---

## Achado 3: DBSCAN e café canephora

Com apenas 86 municípios e 24,4% de ruído, o DBSCAN efetivamente clusteriza ~65 municípios. O limite `DBSCAN_MAX_NOISE_FRACTION = 0.5` da v1 era permissivo demais.

**Ação v2:** reduzir para 0,15 e emitir `coverage_warning` quando dropout > 50%.

---

## Achado 4: CAGR sensível a outliers

CAGR v1 usa primeiro/último ano não nulo — vulnerável a safras atípicas nas extremidades da série.

**Ação v2:** ADR 001 — regressão OLS log-linear sobre todos os anos positivos.

---

## Limitações para a banca

1. Clusters refletem **escala de produção**, não zonas agroecológicas ou padrões de produtividade independentes de tamanho.
2. Soja e café canephora **não representam MG inteiro**.
3. k=2 pode ser estatisticamente ótimo mas **agronomicamente pobre**.
4. Visualizações PCA/t-SNE são projeções 2D — distorção possível em 6D.

---

## Recomendações implementadas na v2

| # | Recomendação | Implementação |
|---|--------------|---------------|
| 1 | CAGR robusto | `compute_cagr()` OLS log-linear + ADR 001 |
| 2 | Calinski-Harabasz | `compute_calinski_harabasz()` no report |
| 3 | Threshold DBSCAN | `DBSCAN_MAX_NOISE_FRACTION = 0.15` |
| 4 | Flag de cobertura | `coverage_warning` quando dropout > 50% |
| 5 | Diagnóstico PCA | `pca_variance_explained`, `multicollinearity_warning` |
| 6 | Plateau de Silhouette | `silhouette_plateau` (k com score ≥ 95% do máximo) |
| 7 | Preservação v1 | `results-v1/` com report.json + 24 HTMLs |

---

## Visualizações

24 gráficos interativos Plotly em [results-v1/plots/](results-v1/plots/):
- `{cultura}_{kmeans|dbscan}_{pca|tsne}.html` para cada uma das 6 culturas.

Use estes HTMLs na defesa para demonstrar separação visual dos clusters e comparar K-Means vs DBSCAN.

---

## Próximos passos (pós-v2)

1. Comparar métricas v1 vs v2 após re-execução (`python -m ml.features` → `python -m ml.clustering`)
2. Avaliar manualmente k=3–4 para cana e milho (interpretabilidade vs Silhouette)
3. Considerar exclusão ou disclaimer explícito para café canephora em MG
4. Explorar k=5–7 para soja dado o plateau de Silhouette

---

## Comparativo v1 vs v2

**v2 run ID:** `8d211d43-e7e7-4fae-b153-a909d8785590` (após CAGR OLS e melhorias metodológicas)

| Mudança | v1 | v2 |
|---------|----|----|
| CAGR | Ponto-a-ponto | OLS log-linear (ADR 001) |
| DBSCAN max ruído | 50% | 15% |
| Métricas extras | — | Calinski-Harabasz, PCA variance, plateau, coverage_warning |
| Café canephora DBSCAN ruído | 24,4% | **2,3%** (eps=1.5 em vez de config com alto ruído) |
| Café canephora coverage_warning | — | **true** |
| Soja coverage_warning | — | **true** |
| k selecionado | 2 (todas) | 2 (todas) — estrutura binária persiste |

**Conclusão v2:** melhorias de diagnóstico e DBSCAN mais rigoroso; partições K-Means permanecem k=2. PC1 explica 55–59% da variância (abaixo do limiar de 60%), logo `multicollinearity_warning=false` em todas as culturas — a estrutura binária não é explicada apenas por um único eixo dominante acima do threshold, mas os nomes de cluster continuam tautológicos.

Artefatos v2 arquivados: [results-v2/report.json](results-v2/report.json) e [results-v2/plots/](results-v2/plots/). Análise completa: [analysis-v2.md](analysis-v2.md).
