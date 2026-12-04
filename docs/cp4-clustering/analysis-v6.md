# Análise v6 — agrupamento sem área, valor e volatilidade

**Execução:** `bd276416-cf18-4d68-b931-dd01bcbf9a4a`, 1º de novembro de 2026. Estado MG. `persisted: false`, `rows_persisted: 0`. A v5 continua sendo a execução de maior `id` no banco e a leitura da tela.

**Artefato:** [results-v6/report.json](results-v6/report.json) | [results-v6/plots/](results-v6/plots/). `estimator.joblib` ficou em `data/processed/clustering-relative/` e não entra no git.

**O que mudou.** Só entram `produtividade_media`, `cagr` e `cv` (ADR 013). Área, valor e volatilidade em toneladas ficam de fora. As features não foram recalculadas. O K é o maior Silhouette entre 2 e 10. A v5, com as seis colunas, permanece a partição principal.

## Cobertura

O descarte usa nulo só nas três colunas. Os totais coincidem com a v5: soja 310/543, milho 850/3, café 742/111, arábica 612/241, canephora 88/765, cana 832/21. Soja e canephora seguem com `coverage_warning`.

## K-Means

| Cultura | K | Silhouette | Tamanhos | Nomes |
| --- | ---: | ---: | --- | --- |
| Soja | 3 | 0,557 | 163 / 1 / 146 | Alta produtividade / Baixa crescimento; Baixa produtividade / Alta crescimento; Média produtividade / Média crescimento |
| Milho | 2 | 0,394 | 424 / 426 | Baixa produtividade / Alta instabilidade; Alta produtividade / Baixa instabilidade |
| Café total | 3 | 0,546 | 473 / 268 / 1 | Alta produtividade / Média crescimento; Média produtividade / Baixa crescimento; Baixa produtividade / Alta crescimento |
| Café arábica | 3 | 0,560 | 440 / 171 / 1 | Alta produtividade / Baixa instabilidade; Baixa produtividade / Baixa crescimento; Média produtividade / Alta crescimento |
| Café canephora | 3 | 0,367 | 41 / 11 / 36 | Alta produtividade / Baixa instabilidade; Média produtividade / Alta instabilidade; Baixa produtividade / Média instabilidade |
| Cana-de-açúcar | 2 | 0,412 | 665 / 167 | Alta produtividade / Baixa instabilidade; Baixa produtividade / Alta instabilidade |

A silhueta cai em relação à v5 em todas (soja 0,724 → 0,557; canephora 0,811 → 0,367). O nome automático deixa de dizer “escala” porque `area_media` não está na matriz. O terceiro grupo da soja é Monte Azul (Norte de Minas), com centroide de CAGR 64. O do café total é Carvalhos. O da arábica é São João do Pacuí. São um município, não uma região.

## Produtividade e escala

`area_media` não entra no ajuste. Ela foi lida depois, em `features_ml`, só para descrever os grupos. A mediana de área do grupo de maior produtividade mediana continua maior que a do outro grupo grande: soja 1.995 ha contra 65 ha, milho 863 ha contra 289 ha, café 641 ha contra 7 ha, arábica 684 ha contra 3 ha, cana 87 ha contra 13 ha. Não há grupo cuja mediana seja alta produtividade e baixa área. Dentro do grupo de maior produtividade há uma minoria com área abaixo da mediana da cultura (16 de 163 na soja, 88 de 426 no milho, 56 de 473 no café, 60 de 440 na arábica, 143 de 665 na cana). Isso é mistura de membros, não o perfil do centro.

## Triângulo, Sul e Mata

A mesorregião é a da API de localidades do IBGE, casada pelo nome do município. Não é feature do modelo. No grupo de maior produtividade, as três regiões entram juntas quando a cultura existe nelas:

- Milho: Sul/Sudoeste 128, Triângulo Mineiro/Alto Paranaíba 61, Zona da Mata 57.
- Café total: Sul 116, Mata 85, Triângulo 38.
- Arábica: Sul 120, Mata 77, Triângulo 38.
- Cana: Mata 112, Sul 90, Triângulo 49.
- Soja, grupo de 163: Triângulo 61 e Sul 43; a Mata não aparece.
- Canephora: os três grupos ficam no Vale do Rio Doce. Triângulo e Sul não têm membro. A Mata aparece no grupo alto (13) e no baixo (4), sem virar grupo próprio.

Sul de Minas e Zona da Mata não se separam.

## DBSCAN

O contraste de densidade não vira a partição principal. No canephora a grade não achou configuração com ruído abaixo de 15%. O fallback ficou com `noise_fraction` 1,0. Essa silhueta não descreve um grupo útil.

## Limite para a banca

A v6 mostra que tirar área, valor e volatilidade muda o K em quatro culturas e abaixa a silhueta. Não produz a zona agroecológica. O grupo de maior produtividade continua sendo o de maior área mediana, e o grupo extra, quando existe, é em três culturas um município de CAGR extremo. A leitura que a demo mostra continua sendo a v5.
