# CP4 — Análise Crítica dos Resultados v2

**Run ID:** `8d211d43-e7e7-4fae-b153-a909d8785590`  
**Estado:** MG | **Linhas persistidas:** 6.858  
**Artefatos:** [results-v2/report.json](results-v2/report.json) | [results-v2/plots/](results-v2/plots/)

## Resumo executivo

O clustering v2 incorpora CAGR robusto (OLS log-linear, ADR 001), DBSCAN com limite de ruído de 15%, Calinski-Harabasz e flags de diagnóstico (PCA, cobertura, plateau de Silhouette). As partições permanecem **estatisticamente coerentes** (Silhouette K-Means 0,48–0,75; DBSCAN 0,50–0,78), mas **agronomicamente limitadas**: K-Means selecionou k=2 em todas as 6 culturas, gerando apenas perfis "baixa escala / baixa produtividade" vs "alta escala / alta produtividade". DBSCAN supera K-Means em Silhouette e Davies-Bouldin em 5 de 6 culturas. Café canephora e soja apresentam `coverage_warning=true` e não representam Minas Gerais como um todo.

---

## Cobertura de municípios

MG possui 853 municípios. A taxa de uso por cultura é o primeiro indicador de confiabilidade:

| Cultura | Usados | Descartados | % cobertura | % descartado | `coverage_warning` | Confiabilidade |
|---------|--------|-------------|-------------|--------------|-------------------|----------------|
| milho | 850 | 3 | 99,6% | 0,4% | false | Alta |
| cana_de_acucar | 832 | 21 | 97,5% | 2,5% | false | Alta |
| cafe | 742 | 111 | 87,0% | 13,0% | false | Média |
| cafe_arabica | 612 | 241 | 71,7% | 28,3% | false | Média-baixa |
| soja | 307 | 546 | 36,0% | **64,0%** | **true** | Média (sub-região) |
| cafe_canephora | 86 | 767 | **10,1%** | **90,0%** | **true** | **Baixa** |

**Interpretação:**

- **Milho e cana-de-açúcar** cobrem praticamente todo o estado — resultados generalizáveis para MG.
- **Café (total e arábica)** têm cobertura razoável, mas 13–28% dos municípios são excluídos por features incompletas (séries curtas ou produção nula em anos-chave).
- **Soja:** 64% de dropout reflete a concentração geográfica no Triângulo Mineiro e noroeste de MG. Os clusters capturam heterogeneidade *dentro* da sub-região sojeira, não do estado inteiro.
- **Café canephora:** apenas 86 municípios (10% do estado). O robusta/canéfora é marginal em MG (cultivo dominante no Espírito Santo). Resultados devem ser apresentados com disclaimer explícito ou omitidos da análise principal.

---

## Diagnóstico PCA

Variância explicada pelos dois primeiros componentes principais (features padronizadas):

| Cultura | PC1 | PC2 | Total (PC1+PC2) | `multicollinearity_warning` |
|---------|-----|-----|-----------------|----------------------------|
| soja | 59,1% | 22,6% | 81,7% | false |
| milho | 58,5% | 22,7% | 81,2% | false |
| cafe_arabica | 56,7% | 23,6% | 80,3% | false |
| cafe | 56,7% | 21,3% | 78,0% | false |
| cana_de_acucar | 55,7% | 22,1% | 77,8% | false |
| cafe_canephora | 55,3% | 19,4% | 74,7% | false |

O limiar de alerta está em PC1 > 60%. Nenhuma cultura disparou `multicollinearity_warning`, mas PC1 entre 55–59% indica concentração relevante de variância numa única direção — tipicamente o eixo **escala/volume** (`area_media`, `valor_medio`, `volatilidade`). Isso enviesa os clusters para refletir tamanho de operação.

**Café canephora** tem a pior cobertura em 2 PCs (74,7%): 25% da variância fica fora dos gráficos PCA/t-SNE, reduzindo a confiabilidade visual.

---

## Métricas K-Means

| Cultura | k | Silhouette | Davies-Bouldin | Calinski-Harabasz | `silhouette_plateau` |
|---------|---|------------|----------------|-------------------|---------------------|
| cana_de_acucar | 2 | **0,749** | 0,680 | **477,0** | [2] |
| milho | 2 | **0,708** | 0,699 | 443,9 | [2] |
| soja | 2 | **0,699** | 0,674 | 161,3 | [2] |
| cafe_canephora | 2 | 0,590 | 0,826 | 45,8 | [2] |
| cafe | 2 | 0,581 | 0,731 | 371,3 | [2] |
| cafe_arabica | 2 | 0,484 | 0,848 | 290,1 | [2] |

### Seleção de k — estrutura binária universal

K-Means escolheu **k=2 para todas as culturas**. A queda de Silhouette de k=2 para k=3 é abrupta:

| Cultura | Sil k=2 | Sil k=3 | Queda relativa |
|---------|---------|---------|----------------|
| cana_de_acucar | 0,749 | 0,424 | −43% |
| milho | 0,708 | 0,350 | −51% |
| soja | 0,699 | 0,464 | −34% |
| cafe_canephora | 0,590 | 0,344 | −42% |
| cafe | 0,581 | 0,426 | −27% |
| cafe_arabica | 0,484 | 0,434 | −10% |

O `silhouette_plateau` contém apenas `[2]` em todas as culturas — nenhum outro k atinge 95% do máximo. Isso confirma partição binária estatisticamente dominante, mas pode refletir redundância entre features (`volatilidade`/`cv`, `area_media`/`valor_medio`) mais do que estrutura agronômica real.

**Exceção parcial — soja:** Silhouette permanece relativamente estável de k=5 (0,483) a k=7 (0,486), sugerindo estrutura multidimensional na sub-região sojeira. Explorar k=5–7 manualmente pode revelar perfis mais ricos.

**Café arábica:** Silhouette 0,484 é o pior K-Means — clusters sobrepostos, partição binária pouco robusta.

---

## Métricas DBSCAN

| Cultura | eps | min_samples | Silhouette | Davies-Bouldin | Calinski-Harabasz | Ruído |
|---------|-----|-------------|------------|----------------|-------------------|-------|
| cana_de_acucar | 2,0 | 3 | **0,775** | **0,244** | 114,7 | 0,96% |
| milho | 1,5 | 3 | 0,723 | **0,270** | 64,2 | 1,53% |
| cafe | 1,5 | 3 | 0,701 | **0,308** | 71,8 | 0,81% |
| soja | 1,5 | 3 | 0,699 | 0,328 | 51,0 | 1,95% |
| cafe_arabica | 1,5 | 3 | 0,650 | 0,382 | 94,9 | 0,82% |
| cafe_canephora | 1,5 | 3 | 0,499 | 0,501 | 16,8 | 2,33% |

### Observações críticas

1. **DBSCAN supera K-Means** em Silhouette e Davies-Bouldin em 5 de 6 culturas. Exceção: café canephora (K-Means 0,590 vs DBSCAN 0,499), onde n=86 prejudica a detecção de densidade.

2. **Ruído ultra-baixo (0,8–2,3%)** com eps=1,5: o DBSCAN está conectando quase todos os pontos no espaço padronizado, comportando-se de forma próxima a um particionamento esférico — não detecta densidade local fina. Para validação real de outliers, seria necessário testar eps menores (0,3–0,7).

3. **Paradoxo Calinski-Harabasz:** CH do K-Means é sistematicamente maior (ex.: cana 477 vs 115 no DBSCAN). O CH favorece clusters esféricos e convexos por construção — comparação enviesada a favor do K-Means. Não deve ser usado isoladamente para escolher algoritmo.

4. **Café canephora v2:** ruído caiu de 24,4% (v1) para 2,3% após limite de 15% e seleção de eps=1,5. Melhoria metodológica, mas a amostra continua insuficiente para generalização.

---

## Comparativo K-Means vs DBSCAN (v2)

| Cultura | Silh. KM | Silh. DB | Δ Sil | DB KM | DB DB | Vencedor (Sil/DB) |
|---------|----------|----------|-------|-------|-------|-------------------|
| cana_de_acucar | 0,749 | **0,775** | +0,026 | 0,680 | **0,244** | DBSCAN |
| milho | 0,708 | **0,723** | +0,015 | 0,699 | **0,270** | DBSCAN |
| soja | 0,699 | 0,699 | ≈0 | 0,674 | **0,328** | Empate / DBSCAN |
| cafe | 0,581 | **0,701** | +0,120 | 0,731 | **0,308** | DBSCAN |
| cafe_arabica | 0,484 | **0,650** | +0,166 | 0,848 | **0,382** | DBSCAN |
| cafe_canephora | **0,590** | 0,499 | −0,091 | 0,826 | 0,501 | K-Means |

**Conclusão:** DBSCAN produz partições mais coesas e separadas na maioria das culturas. A convergência entre algoritmos (ambos com 2 clusters, Silhouettes próximas em cana/milho/soja) reforça a robustez da estrutura binária — mas não a riqueza interpretativa.

---

## Interpretabilidade dos clusters

Todos os 6 cultivos produziram nomes equivalentes:

| Cluster | Nome típico |
|---------|-------------|
| 0 | Baixa escala / Baixa produtividade |
| 1 | Alta escala / Alta produtividade |

### Problemas de interpretabilidade

1. **Nomes idênticos entre culturas** — o clustering replica a mesma dicotomia "pequeno vs grande produtor" independentemente do produto.

2. **Covariância estrutural** — `area_media` e `valor_medio` são altamente correlacionados (valor ≈ f(área × produção)). Incluir ambos amplifica artificialmente a dimensão de escala.

3. **Redundância volatilidade/cv** — desvio absoluto vs relativo da mesma série (`quantidade_produzida`). Duas features codificam informação sobreposta.

4. **CAGR e estabilidade ausentes dos nomes** — municípios de alta escala não necessariamente crescem mais rápido nem são mais estáveis. Perfis como "alta produtividade + crescente + estável" não emergem com k=2.

5. **Granularidade insuficiente para política pública** — a distinção familiar vs agronegócio é válida historicamente (Censo Agropecuário 2017), mas trivial para recomendações técnicas por município.

---

## Achados críticos

### Achado 1: k=2 universal

Causa provável: multicolinearidade entre proxies de escala (`area_media`, `valor_medio`, `volatilidade`) comprime o espaço efetivo de features. O PCA com PC1 em 55–59% confirma dominância de um eixo, mesmo abaixo do threshold de 60%.

### Achado 2: DBSCAN com eps alto e ruído mínimo

Com eps=1,5 no espaço padronizado e <2,5% de ruído, o DBSCAN não opera como detector de densidade local — valida essencialmente a mesma partição do K-Means. Positivo para robustez; limitado para detecção de outliers.

### Achado 3: Cobertura desigual entre culturas

| Cultura | Risco na defesa |
|---------|-----------------|
| cafe_canephora | Generalização inválida para MG (n=86) |
| soja | Escopo geográfico restrito — explicitar sub-região |
| cafe_arabica | Silhouette K-Means baixo (0,484) — clusters frouxos |

### Achado 4: Melhorias v2 não alteraram k

CAGR OLS, DBSCAN mais rigoroso e novas métricas melhoraram diagnóstico e qualidade do DBSCAN em canephora, mas **não mudaram a estrutura binária** selecionada pelo K-Means.

---

## Limitações para a banca

1. Clusters refletem **escala de produção**, não zonas agroecológicas ou padrões de produtividade independentes de tamanho.
2. Soja e café canephora **não representam MG inteiro** (`coverage_warning=true`).
3. k=2 é estatisticamente ótimo mas **agronomicamente pobre** — ausência de perfis intermediários.
4. Visualizações PCA/t-SNE são projeções 2D de espaço 6D — distorção possível (especialmente canephora, 25% de variância fora dos 2 PCs).
5. `volatilidade` e `cv` redundantes; `area_media` e `valor_medio` colineares — feature set pode ser refinado antes de v3.
6. Calinski-Harabasz favorece K-Means por construção — não usar isoladamente para comparar algoritmos.
7. DBSCAN com baixo ruído sugere convergência com K-Means, não descoberta de estrutura de densidade distinta.

---

## Comparativo v1 vs v2

| Aspecto | v1 (`ff585ed7`) | v2 (`8d211d43`) |
|---------|-----------------|-----------------|
| CAGR | Ponto-a-ponto (primeiro/último ano) | OLS log-linear (ADR 001) |
| DBSCAN max ruído | 50% | 15% |
| Calinski-Harabasz | Não | Sim |
| PCA variance / multicollinearity | Não | Sim |
| silhouette_plateau | Não | Sim |
| coverage_warning | Não | Sim |
| Café canephora DBSCAN ruído | 24,4% | **2,3%** |
| Café canephora coverage_warning | — | **true** |
| Soja coverage_warning | — | **true** |
| k selecionado (K-Means) | 2 (todas) | 2 (todas) |

### Delta de métricas selecionadas (v1 → v2)

| Cultura | Algo | Métrica | v1 | v2 | Δ |
|---------|------|---------|----|----|---|
| cafe | K-Means | Silhouette | 0,581 | 0,581 | ≈0 |
| cafe_arabica | K-Means | Silhouette | 0,482 | 0,484 | +0,002 |
| cafe_canephora | DBSCAN | Ruído | 24,4% | 2,3% | −22,1 pp |
| cafe_canephora | DBSCAN | Silhouette | 0,552 | 0,499 | −0,053 |
| cana_de_acucar | K-Means | Silhouette | 0,748 | 0,749 | +0,001 |
| milho | K-Means | Silhouette | 0,706 | 0,708 | +0,002 |

**Conclusão do comparativo:** v2 melhora diagnóstico, rigor do DBSCAN e robustez do CAGR, mas a estrutura binária persiste. Métricas de qualidade permanecem estáveis — a mudança de CAGR OLS teve impacto marginal nas partições finais.

---

## Pontos fortes (para a defesa)

- Pipeline técnico sólido: StandardScaler, seleção de K por Silhouette, grid-search DBSCAN, diagnósticos PCA.
- **Cana e milho:** Silhouette > 0,70 em ambos os algoritmos — resultado de alta qualidade e defensável.
- Cobertura excelente para milho (99,6%) e cana (97,5%).
- Reprodutibilidade: `RANDOM_STATE = 42`, pipeline determinístico.
- Versionamento: v1 preservada em `results-v1/`, v2 em `results-v2/`.
- Flags de diagnóstico permitem transparência na banca (`coverage_warning`, `multicollinearity_warning`, `silhouette_plateau`).

---

## Recomendações pós-v2

| # | Recomendação | Prioridade |
|---|--------------|------------|
| 1 | Retirar `cafe_canephora` da análise principal ou apresentar em box isolado com aviso de n=86 | Alta |
| 2 | Contextualizar soja com mapa da sub-região coberta (Triângulo Mineiro) | Alta |
| 3 | Justificar k=2 como achado (bimodalidade escala) com referência ao Censo Agropecuário | Média |
| 4 | Avaliar k=3–4 manualmente para cana e milho (interpretabilidade vs Silhouette) | Média |
| 5 | Explorar k=5–7 para soja dado plateau de Silhouette em k≥5 | Média |
| 6 | Refatorar features para v3: remover `volatilidade` (manter `cv`); avaliar remover `valor_medio` | Baixa |
| 7 | Testar DBSCAN com eps ∈ {0,3, 0,5, 0,7} para validar detecção de densidade real | Baixa |

---

## Visualizações

24 gráficos interativos Plotly em [results-v2/plots/](results-v2/plots/):

- `{cultura}_{kmeans|dbscan}_{pca|tsne}.html` para cada uma das 6 culturas.

Use estes HTMLs na defesa para demonstrar separação visual dos clusters e comparar K-Means vs DBSCAN.

---

## Referências

- [README.md](README.md) — escopo e pipeline CP4
- [analysis-v1.md](analysis-v1.md) — análise crítica v1 e histórico de melhorias
- [../decisions/001-cagr-robust-log-ols.md](../decisions/001-cagr-robust-log-ols.md) — ADR do CAGR robusto
- [results-v1/report.json](results-v1/report.json) — artefatos v1 arquivados
