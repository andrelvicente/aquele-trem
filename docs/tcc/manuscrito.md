# Aquele Trem

Fonte de trabalho a partir da transcrição de `Trabalho_andre.silva - Google Docs.pdf` (1º de novembro de 2026). Conteúdo alinhado às execuções vigentes: agrupamento `docs/cp4-clustering/results-v5/report.json` e predição `docs/cp5-prediction/results-v6/report.json` (ADR 011, teste 2020–2025). O teste de sensibilidade do agrupamento está em `docs/cp4-clustering/results-v6/` (ADR 013). A partição principal continua sendo a v5.

Formato de trabalho, sem modelo visual do IFTM. O parecer de revisão ao final deste arquivo fica fora do corpo exportado. A sequência de comandos de reprodução está no Apêndice A.

Autor: André Luiz Vicente Silva. Orientador: Carlos Magno Queiroz. Coorientador: Clarimundo Machado Jr. IFTM, Campus Uberlândia Centro, 2026.

Folha de aprovação ainda com data “XX de xxxxxxxxxx de 2026” e dois convites “Prof. Dr. Nome Completo, IFTM”.

Título: Aquele Trem: Plataforma Inteligente para Análise, Agrupamento e Predição da Produção Agrícola Municipal de Minas Gerais utilizando técnicas de Inteligência Artificial.

---

# Resumo

A leitura da Produção Agrícola Municipal (PAM) do IBGE em Minas Gerais demanda instrumentos que combinem segmentação de unidades espaciais, previsão temporal e consulta fundamentada em dados estruturados. Este trabalho apresenta a plataforma Aquele Trem, desenvolvida a partir da tabela SIDRA 5457 (anos 2000–2025; culturas soja, milho, cana-de-açúcar, café total, café arábica e café canephora). O painel do Sudeste contém 1.662 municípios e 259.272 registros. Integram-se engenharia de dados, K-Means, DBSCAN, modelos de regressão e um catálogo de consultas cujo número citado (grounding numérico) provém de ferramentas SQL parametrizadas, sem geração livre de SQL pelo modelo de linguagem. Na partição principal, o K-Means selecionou K = 2 nas seis culturas e separou magnitude absoluta de produção (escala), e não zona agroecológica. No teste 2020–2025, o modelo reportado — escolhido pelo menor RMSE de validação em 2018–2019 — não superou a persistência em MAE; café total e café arábica reduziram o RMSE, com MAE ainda superior ao da persistência. Café arábica e canephora dispõem de treino com features completas apenas em 2017–2019. O chat responde um catálogo fechado e recusa clima, preço e anos fora de 2000–2025. A contribuição metodológica é o protocolo de avaliação: R² pooled elevado não constitui evidência de capacidade preditiva intra-municipal, e o número citado coincide com o valor da tabela.

Palavras-chave: inteligência artificial; aprendizado de máquina; agronegócio; minas gerais; fundamentação numérica; recuperação aumentada por geração.

# Abstract

Municipal agricultural statistics for Minas Gerais require tools that combine spatial segmentation, temporal forecasting, and grounded querying of structured data. This work presents the Aquele Trem platform, built from IBGE PAM table SIDRA 5457 (2000–2025; soybeans, corn, sugarcane, total coffee, arabica, and canephora). The Southeast panel has 1,662 municipalities and 259,272 rows. The system integrates data engineering, K-Means, DBSCAN, regression models, and a closed query catalog in which cited numbers come from parameterized SQL tools; the language model does not write SQL. On the main partition, K-Means selected K = 2 for every crop and separated production scale rather than agroecological zone. On the 2020–2025 test, the reported model — chosen by lowest 2018–2019 validation RMSE — did not beat persistence on MAE. Total coffee and arabica improved RMSE while MAE remained worse. Arabica and canephora have usable training years only in 2017–2019. The chat answers a closed catalog and refuses climate, prices, and years outside 2000–2025. The contribution is the evaluation protocol: a high pooled R² is not an intra-municipal harvest signal, and a cited number is the table value.

Keywords: artificial intelligence; machine learning; agribusiness; minas gerais; numerical grounding; retrieval-augmented generation.

# 1 Introdução

A agricultura constitui um dos pilares da economia de Minas Gerais, com liderança nacional no café e participação relevante em soja, milho e cana-de-açúcar. A leitura municipal dessa produção depende da Pesquisa Agrícola Municipal (PAM) do IBGE, tabela SIDRA 5457 (IBGE, 2026). O problema científico tratado neste trabalho é a articulação de três tarefas clássicas sobre um painel espaço-temporal: (i) segmentação não supervisionada de unidades espaciais heterogêneas; (ii) previsão de séries em painel confrontada a um baseline ingênuo; e (iii) geração de respostas fundamentadas em dados estruturados (Lewis et al., 2020; Ji et al., 2023).

A plataforma Aquele Trem cobre o período 2000–2025 e as culturas soja, milho, cana-de-açúcar, café total, café arábica e café canephora. O painel do Sudeste contém 1.662 municípios e 259.272 linhas (1.662 × 6 × 26). A unidade de análise é o par município–cultura.

**Justificativa.** A PAM é a série anual oficial de lavoura municipal, porém sua leitura agregada obscurece heterogeneidade local e convida interpretações otimistas de métricas de ajuste. Uma plataforma integrada permite auditar agrupamentos, comparar previsões à persistência e citar números rastreáveis à tabela, reduzindo o risco de alucinação numérica em interfaces conversacionais (Ji et al., 2023).

**Delimitação.** A única fonte é a SIDRA 5457. Não se incorporam clima, preço de mercado, sensoriamento remoto nem outras APIs. O recorte analítico principal é Minas Gerais; o ETL também processa São Paulo, Rio de Janeiro e Espírito Santo. O chat restringe-se a municípios mineiros, às seis culturas, às cinco variáveis PAM e aos anos 2000–2025. Clima, preço, município de outro estado e ano a partir de 2026 são recusados. Os moldes de pergunta estão em `docs/tcc/perguntas.md`.

**Hipóteses.** Formuladas como proposições testáveis:

- **H1.** Os municípios mineiros formam perfis agrícolas distintos de natureza agroecológica ou regional. Critério de refutação: a partição principal não recupera mesorregiões (Sul de Minas, Zona da Mata, Triângulo Mineiro/Alto Paranaíba) como grupos próprios e o eixo dominante é a escala.
- **H2.** Modelos supervisionados superam a persistência ŷ(t) = y(t−1) em erro absoluto médio (MAE) no teste temporal. Critério de refutação: o modelo reportado não apresenta MAE inferior ao da persistência.
- **H3.** A consulta em linguagem natural fundamenta-se no valor da tabela. Critério de aceitação parcial: acordo com gabarito interno no catálogo fechado; ausência de avaliação externa impede generalização.

O objetivo geral é a plataforma integrada. Os objetivos específicos são a engenharia de dados da PAM, o agrupamento por cultura, a predição com avaliação temporal honesta e a consulta com número citado. Neste sistema, o número não deriva do trecho recuperado por similaridade semântica; deriva de ferramenta SQL, e o modelo de linguagem apenas narra fatos já calculados (ADR 007), em contraste com a recuperação textual clássica de Lewis et al. (2020).

# 2 Referencial teórico

## 2.1 A PAM em Minas Gerais

A PAM é a pesquisa anual do IBGE sobre a lavoura municipal (IBGE, 2026). A série utilizada cobre 2000–2025 e registra área plantada, área colhida, quantidade produzida, rendimento médio e valor da produção. O extrato empregado não traz código de município; a identidade é o par nome e UF. O Censo Agropecuário 2017 descreve a estrutura dos estabelecimentos e não substitui a série anual da PAM (IBGE, 2019).

## 2.2 Princípios de agrupamento

O agrupamento é um problema mal posto: múltiplas partições podem ser coerentes sob critérios distintos (Jain, 2010). K-Means minimiza a distância a centroides sob K fixo (MacQueen, 1967). DBSCAN forma grupos por densidade e admite ruído (Ester et al., 1996). Critérios internos — silhueta (Rousseeuw, 1987), Davies-Bouldin (Davies; Bouldin, 1979) e Calinski-Harabasz — medem homogeneidade intra-grupo e separação inter-grupo na mesma amostra em que a partição foi ajustada. Neste trabalho, o K é o maior valor de silhueta entre 2 e 10; essa silhueta é, portanto, in-sample e não constitui validação externa da estrutura.

## 2.3 Princípios de predição em painel

Em dados de painel, a variância entre unidades (municípios de tamanhos distintos) e a variação temporal intra-unidade não coincidem (Baltagi, 2021). O R² pooled pode ser elevado apenas pela heterogeneidade de escala; o R² within, após remover a média do município, avalia se o modelo acompanha o ano. A persistência ŷ(t) = y(t−1) é o baseline ingênuo de referência (Hyndman; Athanasopoulos, 2021). MAE e RMSE medem erro em toneladas. A seleção de modelo e a estimação de desempenho em séries temporais exigem respeito à ordem temporal, sob pena de vazamento de informação (Bergmeir; Benítez, 2012; Cerqueira; Torgo; Mozetič, 2020; Hastie; Tibshirani; Friedman, 2009). O modelo reportado é o de menor RMSE de validação em 2018–2019, com ajuste em ano ≤ 2017; o RMSE do teste 2020–2025 não participa da escolha (ADR 011).

## 2.4 Fundamentação factual na geração de linguagem

Lewis et al. (2020) formalizam a recuperação aumentada por geração (RAG) para tarefas intensivas em conhecimento. Em geradores de linguagem, a alucinação — conteúdo não sustentado pela fonte — permanece risco central (Ji et al., 2023). Neste sistema, a tonelada não provém do trecho recuperado: um parser de regras escolhe a ferramenta, a ferramenta executa SQL com parâmetros e o modelo apenas redige a frase com os fatos já devolvidos. Se a frase contém número ausente na ferramenta, a narrativa é omitida. Denomina-se número citado essa fundamentação numérica por ferramenta (numerical grounding).

## 2.5 Trabalhos relacionados

Van Klompenburg, Kassahun e Catal (2020) revisam previsão de safra com aprendizado de máquina e observam predominância de covariáveis climáticas e de solo. O presente trabalho delimita-se à PAM, sem clima, e enfatiza o confronto explícito com a persistência.

Aparecido e Rolim (2018) modelam a produtividade de café arábica em Minas Gerais com déficit hídrico, calibrando anos de alta e baixa produtividade em razão da bienalidade. Freitas et al. (2024) aplicam Random Forest e XGBoost à produtividade de arábica em Minas Gerais e incluem indicador de bienalidade. Este TCC não modela clima nem bienalidade como feature; discute a bienalidade apenas como hipótese interpretativa do desempenho da persistência no café.

Na avaliação temporal, Bergmeir e Benítez (2012) e Cerqueira, Torgo e Mozetič (2020) alertam para dependência temporal e não estacionariedade na estimação de desempenho. O protocolo adotado (treino ≤ 2019; seleção em 2018–2019; teste 2020–2025) alinha-se a essa literatura. Baltagi (2021) fundamenta a distinção entre variação entre e dentro das unidades, traduzida aqui em R² pooled e R² within.

Na consulta, Lewis et al. (2020) recuperam trechos textuais; Ji et al. (2023) sistematizam a alucinação. A contribuição deste trabalho é deslocar o número da narrativa para a ferramenta SQL (ADR 007), medindo acordo com gabarito interno e declarando a ausência de avaliador externo.

# 3 Metodologia

A pesquisa é aplicada, quantitativa e experimental, com delineamento comparativo contra baselines. A fonte única é a tabela SIDRA 5457. A carga inclui os quatro estados do Sudeste. O café total já agrega arábica e canephora; somar as três séries conta a lavoura duas vezes.

**Unidade de análise.** Par município–cultura, com medidas anuais da PAM. A identidade municipal é o par nome e UF.

**Variáveis.** Cinco medidas PAM; features de perfil histórico (produtividade média, CAGR log-linear, volatilidade, CV, área média, valor médio); features temporais de predição (lags, médias móveis, defasagens de área e rendimento, baseline municipal).

**Critérios de avaliação.** Agrupamento: silhueta in-sample, Davies-Bouldin, Calinski-Harabasz e leitura dos tamanhos e nomes dos grupos. Predição: MAE e RMSE em toneladas, R² pooled e R² within, com a persistência como baseline. Consulta: acordo de intenção e de ferramenta com gabarito interno; fidelidade ponta a ponta em amostra do catálogo.

**Ameaça à validade.** Interna: silhueta na mesma matriz que escolhe K; split temporal único; janela de validação de dois anos. Externa: cobertura incompleta em soja e canephora; ausência de frases externas no chat. De construto: features de escala induzem partição por magnitude; séries de arábica e canephora com features completas só em 2017–2019 limitam a leitura preditiva dessas culturas.

A implementação utiliza Python 3.12, PostgreSQL 16, Scikit-learn, XGBoost e Streamlit. O pgvector armazena documentos analíticos e embeddings. Não há API FastAPI nem interface React na execução entregue. Sentinelas: `-` → 0,0 (ausência); `..` → nulo (confidencial); `...` → nulo (não aplicável). O painel processado tem 259.272 linhas na chave município–ano–cultura, com as cinco variáveis em colunas. A reprodutibilidade é apoiada pelos artefatos arquivados, pelas ADRs e pelos comandos do Apêndice A (Wilkinson et al., 2016).

# 4 Desenvolvimento

Este capítulo descreve a implementação sob requisitos de projeto — separação de responsabilidades, idempotência, rastreabilidade e determinismo — e o encadeamento dos módulos. O desenvolvimento seguiu checkpoints sequenciais (CP0 a CP8; não há CP7), cada um fechando uma entrega verificável.

## 4.1 Visão geral da arquitetura

O fluxo em camadas transforma o CSV wide da SIDRA 5457 em painel normalizado, persiste-o em banco relacional, alimenta features, agrupamento e predição, e expõe consulta e visualização. O recorte analítico principal é Minas Gerais; o ETL processa também SP, RJ e ES.

Figura 1 — Arquitetura em camadas, da tabela SIDRA 5457 ao Streamlit.

```mermaid
flowchart TD
  csv["CSV wide SIDRA 5457"] --> etl["ETL"]
  etl --> store["Parquet e PostgreSQL"]
  store --> feat["features"]
  feat --> ml["agrupamento e predição"]
  ml --> consulta["consulta"]
  consulta --> tela["Streamlit"]
```

Tabela 1 — Stack tecnológica consolidada.

| Camada | Tecnologias |
| --- | --- |
| Linguagem | Python 3.12 |
| Processamento | Pandas, Polars |
| Persistência | PostgreSQL 16 + extensão pgvector |
| Modelagem | Scikit-learn, XGBoost |
| Consulta e documentos | LlamaIndex, embeddings OpenAI |
| Backend de dados | SQLAlchemy, Alembic, Pydantic |
| Interface | Streamlit, Plotly, Folium |

Durante o planejamento cogitou-se React com FastAPI. Na execução, adotou-se Streamlit por integrar visualizações, mapas e chat em um único aplicativo Python. O núcleo analítico permanece independente da camada de apresentação.

## 4.2 Engenharia de dados (ETL)

Sem contrato de dados auditável, agrupamento e predição perdem rastreabilidade. O extrator detecta blocos `Variável -` no CSV wide e produz painel na chave município–ano–cultura, com as cinco variáveis numéricas em colunas. As seis culturas são soja, milho, cana-de-açúcar, café total, café arábica e café canephora.

Tabela 2 — Tratamento de sentinelas do IBGE.

| Sentinela no CSV | Tratamento |
| --- | --- |
| `-` | Convertido para 0,0 (ausência de produção) |
| `..` | Convertido para nulo (dado confidencial) |
| `...` | Convertido para nulo (não aplicável) |

Após a limpeza, aplica-se filtro regional ao Sudeste. O resultado totaliza 259.272 linhas (1.662 × 6 × 26), acompanhado de relatório de qualidade. O pipeline é determinístico e coberto por testes automatizados.

Figura 2 — ETL da SIDRA 5457: blocos, sentinelas, filtro do Sudeste e painel de 259.272 linhas.

```mermaid
flowchart TD
  bloco["blocos Variável - no CSV wide"] --> longo["painel município-ano-cultura"]
  longo --> traco["- convertido para 0.0"]
  longo --> conf[".. convertido para nulo, confidencial"]
  longo --> na["... convertido para nulo, não aplicável"]
  traco --> filtro["filtro regional: Sudeste"]
  conf --> filtro
  na --> filtro
  filtro --> parquet["Parquet: 259.272 linhas"]
```

## 4.3 Camada de persistência

Os dados normalizados são carregados em PostgreSQL com pgvector. As migrações são versionadas com Alembic; a carga é idempotente. O índice HNSW em embeddings acelera a busca vetorial do ramo documental. A infraestrutura local é provisionada via Docker Compose, com configuração externa ao código.

Tabela 3 — Entidades principais do esquema.

| Tabela | Finalidade |
| --- | --- |
| municipios | Cadastro dos municípios (1.662 no Sudeste) |
| culturas | Catálogo das seis culturas |
| producao_agricola | Série temporal (259.272 registros) |
| features_ml | Indicadores por município e cultura (9.972 linhas esperadas) |
| clusters | Resultados de agrupamento (K-Means e DBSCAN) |
| predicoes | Previsões por modelo, município, cultura e ano |
| documentos_rag | Textos analíticos e vetores |

## 4.4 Engenharia de features

Antes do agrupamento, cada par município–cultura recebe um perfil numérico da série 2000–2024. O CAGR por regressão log-linear (ADR 001) é mais robusto a anos atípicos do que a razão pontual entre extremos. O resultado esperado em `features_ml` é 9.972 linhas (1.662 × 6). A amostra de agrupamento em Minas Gerais é a coluna Usados do Capítulo 5 (soma 3.434 pares; teto 853 × 6 = 5.118).

Tabela 4 — Features do perfil município–cultura.

| Feature | Descrição | Fórmula |
| --- | --- | --- |
| produtividade_media | Rendimento médio histórico | Média de rendimento_medio |
| cagr | Taxa composta de crescimento | exp(β) − 1, OLS log-linear sobre anos com produção positiva |
| volatilidade | Oscilação da produção | Desvio-padrão amostral de quantidade_produzida |
| cv | Estabilidade relativa | σ / μ da produção |
| area_media | Escala de plantio | Média de area_plantada |
| valor_medio | Valor econômico médio | Média de valor_producao |

Figura 3 — Features do par município–cultura. A partição principal usa as seis colunas; o teste de sensibilidade (seção 5.2.1) retém produtividade média, CAGR e CV.

```mermaid
flowchart TD
  serie["série histórica 2000–2024"] --> pm["produtividade_media"]
  serie --> cagr["cagr: exp de beta menos 1, OLS log-linear"]
  serie --> vol["volatilidade em toneladas"]
  serie --> cv["cv: sigma / mu"]
  serie --> area["area_media"]
  serie --> valor["valor_medio"]
  pm --> v5["partição principal: seis colunas"]
  cagr --> v5
  vol --> v5
  cv --> v5
  area --> v5
  valor --> v5
  pm --> v6["teste de sensibilidade"]
  cagr --> v6
  cv --> v6
  vol --> ret["teste retira área, valor e volatilidade"]
  area --> ret
  valor --> ret
```

## 4.5 Módulo de agrupamento

O agrupamento segmenta municípios mineiros cultura a cultura. Features são padronizadas (StandardScaler). O K-Means seleciona K ∈ {2,…,10} pela maior silhueta in-sample; a curva de inércia permanece no relatório para auditoria e não escolhe o K. O DBSCAN percorre a grade eps ∈ {0,3; 0,5; 0,7; 1,0; 1,5; 2,0} e min_samples ∈ {3; 5; 10}, descartando configurações com mais de 15% de ruído. Métricas: Silhouette, Davies-Bouldin e Calinski-Harabasz; diagnósticos de PC1 e cobertura. Municípios com features incompletas são excluídos por cultura. A partição principal grava em `clusters` e alimenta a interface; o teste de sensibilidade sem features de escala não grava em `clusters`.

Figura 4 — Agrupamento por cultura. A tela permanece na partição principal; o ramo de sensibilidade não grava em `clusters`.

```mermaid
flowchart TD
  matriz["matriz por cultura, municípios de Minas Gerais"] --> scaler["StandardScaler"]
  scaler --> km["K-Means: K de 2 a 10 pelo maior Silhouette"]
  scaler --> db["DBSCAN: grade de eps e min_samples"]
  db --> ruido["descarte se ruído acima de 15%"]
  km --> met["Silhouette, Davies-Bouldin, Calinski-Harabasz, PC1"]
  ruido --> met
  met --> clusters["tabela clusters"]
  clusters --> tela["tela na partição principal"]
  v6in["sensibilidade: produtividade média, CAGR e CV"] --> v6k["K pelo maior Silhouette entre 2 e 10"]
  v6k --> v6out["não grava em clusters"]
```

## 4.6 Módulo de predição

O módulo estima `quantidade_produzida` por município e cultura. A validação respeita a ordem temporal (Bergmeir; Benítez, 2012; Cerqueira; Torgo; Mozetič, 2020): treino com ano ≤ 2019 e teste 2020–2025, sem embaralhamento. O modelo reportado é o de menor RMSE de validação em 2018–2019, com ajuste em ano ≤ 2017; o RMSE de teste não vota (ADR 011). A execução reportada é `docs/cp5-prediction/results-v6/report.json` (`run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`, gerado em 2026-10-24), com 84.255 linhas persistidas em `predicoes`. A escolha pelo RMSE de teste, usada em execução anterior, não é a reportada.

Tabela 5 — Modelos comparativos.

| Modelo | Papel |
| --- | --- |
| Regressão Linear | Baseline interpretável |
| Ridge | Baseline regularizado (alphas 0,1; 1; 10; 100) |
| XGBoost | Modelo não linear; grade de max_depth ∈ {2,3,4,5} e early stopping |
| Persistência | Baseline ingênuo: ŷ = y(t−1) |
| linear_within | Exploração de efeito fixo municipal |

O conjunto supervisionado compreende 11 variáveis: lags 1–3, médias móveis 3 e 5, ano, variação percentual, defasagens de área plantada, área colhida e rendimento médio, e baseline municipal (média de treino). Forward-fill nas variáveis PAM mitiga lacunas pontuais (ADR 005). Café arábica e canephora só apresentam linhas de treino com lags completos em 2017–2019, o que limita a leitura dessas duas culturas.

A avaliação reportada é one-step com lags observados na história real. Em diagnóstico separado, a simulação multi-step alimenta o lag seguinte com a produção prevista e congela área e rendimento no último ano de treino (ADR 011); esse diagnóstico não substitui a tabela do Capítulo 5.

## 4.7 Consulta: número citado e ramo documental

A consulta combina dois caminhos (Figura 5). O caminho principal — e a contribuição — é o do número citado: parser de regras, ferramenta SQL parametrizada, fatos devolvidos e narrativa condicionada à presença de cada número na ferramenta (ADR 007). Sem chave de API, o número ainda é exibido. Com chave, a narrativa só permanece se cada número da frase estiver na ferramenta; caso contrário, a frase é omitida. O modelo de linguagem não escreve SQL.

O caminho secundário gera documentos analíticos por município e cultura, gera embeddings (`text-embedding-3-small`) e recupera trechos para perguntas sem ferramenta dedicada (glossário e perfil). Esse ramo aproxima-se da RAG textual de Lewis et al. (2020); o número de produção, ranking e backtest não depende dele. A palavra-chave “recuperação aumentada por geração” nomeia o contraste com Lewis et al. (2020): aqui a fundamentação do número é a ferramenta, não o trecho.

Figura 5 — Dois caminhos de consulta. O superior é o número citado; o inferior é o ramo documental.

```mermaid
flowchart TD
  frase["frase"] --> parser["parser de regras"]
  parser --> intencao["intenção"]
  intencao --> sql["ferramenta SQL com parâmetros"]
  sql --> numero["número citado"]
  numero --> narrativa["narrativa só com fatos da ferramenta"]
  narrativa --> omissao["número ausente na ferramenta é omitido"]
  intencao --> recusa["recusa: clima, preço, ano fora de 2000–2025"]
  doc["texto analítico por município e cultura"] --> emb["embedding text-embedding-3-small"]
  emb --> indice["documentos_rag e índice HNSW"]
  indice --> fontes["fontes recuperadas"]
  fontes --> geracao["geração de resposta"]
```

Os documentos incluem produção média, CAGR, estabilidade (CV), cluster da partição principal e a previsão do modelo reportado para o ano de teste. A orquestração admite `gpt-4o-mini` ou `gemini-1.5-flash`, configurável por ambiente.

## 4.8 Interface web integrada

A interface Streamlit expõe Dashboard (mapa por cluster), Análise Municipal (série e previsão), Clusters (centroides) e Chat. As consultas ao banco encapsulam-se em camada de acesso a dados, de modo que visualizações e chat reflitam os mesmos resultados dos pipelines.

## 4.9 Organização e reprodutibilidade

A reprodutibilidade é apoiada por `RANDOM_STATE = 42`, versionamento de resultados em `docs/cp{N}-*/results-v*/`, ADRs e CI (lint, typecheck, testes), em espírito alinhado aos princípios FAIR de rastreabilidade (Wilkinson et al., 2016). A sequência completa de execução consta do Apêndice A.

Figura 6 — Sequência de execução, do dado bruto à interface (detalhe no Apêndice A).

```mermaid
flowchart TD
  c1["1. infraestrutura e migrações"] --> c2["2. ETL e carga"]
  c2 --> c3["3. features, agrupamento e predição"]
  c3 --> c4["4. documentos e interface"]
```

# 5 Resultados e discussão

Os números deste capítulo provêm de execuções arquivadas. Agrupamento principal: `docs/cp4-clustering/results-v5/report.json` (`run_id` `bb80da1c-965e-4fa3-a3d3-7d16d298a1c9`). Predição: `docs/cp5-prediction/results-v6/report.json` (`run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`). A silhueta é in-sample.

## 5.1 Cobertura

**Achado.** Minas Gerais entra com 853 municípios; em toda cultura, usados mais descartados somam 853. Soja e canephora não representam o estado.

Tabela 6 — Cobertura e métricas do K-Means na partição principal.

| Cultura | Usados | Descartados | K | Silhouette | Davies-Bouldin | Calinski-Harabasz | PC1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | 310 | 543 | 2 | 0,724 | 0,620 | 160,3 | 0,591 |
| Milho | 850 | 3 | 2 | 0,708 | 0,689 | 448,2 | 0,587 |
| Café total | 742 | 111 | 2 | 0,568 | 0,750 | 373,9 | 0,568 |
| Café arábica | 612 | 241 | 2 | 0,490 | 0,834 | 291,7 | 0,567 |
| Café canephora | 88 | 765 | 2 | 0,811 | 0,123 | 49,4 | 0,559 |
| Cana-de-açúcar | 832 | 21 | 2 | 0,767 | 0,620 | 478,1 | 0,559 |

**Interpretação.** PC1 situa-se entre 0,559 e 0,591. O aviso de multicolinearidade só dispara acima de 0,60; a soja em 0,591 não o acende. O descarte mistura município sem produção e município cuja série não fecha a fórmula das features.

## 5.2 O que o agrupamento separa

**Achado.** K = 2 nas seis culturas; o platô da silhueta é [2]. Os nomes automáticos são “Baixa escala / Baixa produtividade” e “Alta escala / Alta produtividade” (na cana a ordem dos adjetivos inverte). O grupo alto é pequeno: soja 12 de 310; milho 29 de 850; café total 83 de 742; arábica 76 de 612; cana 23 de 832; canephora 1 de 88 (Santa Rita do Itueto), com silhueta 0,811 que descreve um ponto isolado. Sul de Minas e Zona da Mata não formam grupos próprios.

**Evidência complementar.** DBSCAN supera o K-Means em silhueta em milho (0,747 contra 0,708), café total (0,702 contra 0,568), arábica (0,655 contra 0,490) e cana (0,777 contra 0,767). Na soja o K-Means fica à frente (0,724 contra 0,700); no canephora, muito à frente (0,811 contra 0,470).

**Interpretação.** A seleção de K = 2 por silhueta máxima sobre variáveis que incluem área, valor e volatilidade em toneladas tende a isolar outliers de magnitude (Jain, 2010). A leitura sustentada é a de eixo de escala, com grupo alto pequeno.

### 5.2.1 Teste sem as features de escala

A partição principal permanece a das seis colunas. O teste de sensibilidade (`docs/cp4-clustering/results-v6/report.json`, `run_id` `bd276416-cf18-4d68-b931-dd01bcbf9a4a`, ADR 013) reagrupa só produtividade média, CAGR e CV. O K deixa de ser 2 em soja, café total, arábica e canephora (passam a 3); milho e cana permanecem em 2. A silhueta cai em cinco culturas: soja de 0,724 para 0,557; milho de 0,708 para 0,394; café total de 0,568 para 0,546; canephora de 0,811 para 0,367; cana de 0,767 para 0,412. Na arábica a silhueta sobe de 0,490 para 0,560, ainda com K = 3 e um grupo unitário de CAGR extremo. O terceiro grupo da soja, do café total e da arábica é um município com CAGR extremo (Monte Azul, Carvalhos, São João do Pacuí), não uma região. A área, lida depois e fora do ajuste, continua maior na mediana do grupo de maior produtividade (1.995 ha contra 65 ha na soja; 641 ha contra 7 ha no café total). Não há grupo cuja mediana seja alta produtividade e baixa área. Mesorregiões entram no mesmo grupo quando a cultura existe nelas. O teste reforça a leitura de escala; a tela permanece na partição principal.

## 5.3 Predição no teste 2020–2025

**Achado.** O alvo é a quantidade produzida. O modelo reportado é o de menor RMSE de validação em 2018–2019. A persistência apresenta MAE menor ou igual ao do modelo reportado nas seis culturas (empatam milho e canephora).

Figura 7 — Protocolo temporal da predição.

```mermaid
flowchart TD
  alvo["alvo: quantidade_produzida"] --> treino["treino com ano ≤ 2019"]
  treino --> rl["Regressão Linear"]
  treino --> ridge["Ridge"]
  treino --> xgb["XGBoost"]
  treino --> pers["Persistência"]
  treino --> lw["linear_within"]
  rl --> sel["modelo reportado: menor RMSE em 2018–2019 com ajuste ≤ 2017"]
  ridge --> sel
  xgb --> sel
  pers --> sel
  lw --> sel
  sel --> teste["teste 2020–2025, lags observados"]
  teste --> comp["comparação com a persistência"]
```

Tabela 7 — Desempenho no teste 2020–2025 (MAE e RMSE em toneladas).

| Cultura | Modelo reportado | MAE do modelo | MAE da persistência | RMSE do modelo | RMSE da persistência | R² pooled | R² within do modelo | R² within da persistência |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | Ridge | 7.016,1 | 4.863,0 | 15.066,4 | 14.024,1 | 0,957 | 0,331 | −0,153 |
| Milho | Persistência | 2.193,7 | 2.193,7 | 10.712,1 | 10.712,1 | 0,854 | −0,683 | −0,683 |
| Café total | Ridge | 906,6 | 868,7 | 2.295,5 | 2.794,7 | 0,858 | −0,521 | −1,498 |
| Café arábica | XGBoost | 938,3 | 918,9 | 2.363,5 | 2.886,3 | 0,856 | −0,123 | −1,500 |
| Café canephora | Persistência | 106,8 | 106,8 | 354,1 | 354,1 | 0,908 | −0,030 | −0,030 |
| Cana-de-açúcar | Regressão linear | 14.263,3 | 12.182,3 | 74.526,7 | 73.472,3 | 0,982 | 0,123 | −0,048 |

**Evidência adicional.** A única vitória de MAE no teste é café total no XGBoost (860,3 t contra 868,7 t), modelo que não é o reportado. Café total e arábica melhoram o RMSE em 17,9% e 18,1%; soja piora 7,4%; cana piora 1,4%. Arábica e canephora só têm feature completa em 2017–2019.

**Interpretação.** O R² pooled elevado (0,854 a 0,982) descreve diferença de tamanho entre municípios. O R² within positivo apenas em soja (0,331) e cana (0,123) coexiste com MAE pior que o da persistência. Os resultados não sustentam a interpretação de capacidade preditiva que antecipe a safra melhor do que repetir o ano anterior. Hipotetiza-se que a bienalidade do café (Aparecido; Rolim, 2018; Freitas et al., 2024) contribua para o ganho de RMSE sem ganho de MAE nessas culturas; essa leitura é conjectura, pois a bienalidade não foi modelada.

## 5.4 O que o chat responde

**Achado.** O caminho do número é parser, ferramenta SQL e número citado. Sem chave de API o número ainda sai; com chave, a narrativa só permanece se cada número da frase estiver na ferramenta.

Figura 8 — Sequência da consulta com número citado.

```mermaid
sequenceDiagram
  participant F as Frase
  participant P as Parser de regras
  participant S as Ferramenta SQL
  participant M as Modelo de linguagem
  F->>P: intenção
  alt clima, preço ou ano fora de 2000–2025
    P-->>F: recusa
  else catálogo
    P->>S: SQL com parâmetros
    S-->>F: número citado
    opt com chave de API
      S->>M: fatos já devolvidos
      alt cada número da frase está na ferramenta
        M-->>F: narrativa
      else número ausente na ferramenta
        M-->>F: frase omitida
      end
    end
  end
```

O catálogo cobre valor de um ano, série, variação, ranking, comparação, total estadual, participação, cluster, backtest e cobertura. “Café” sem variante é o total. A avaliação interna (v3: 291 rótulos; fidelidade 1,00 nas 40 primeiras perguntas de valor pontual; v4: 297 rótulos com acerto 1,00 de intenção e acordo da ferramenta em 134 consultas) mede acordo com gabarito do autor. O arquivo de frases externas contém 0 frases; não há avaliação externa. O 1,00 permanece com esse escopo.

## 5.5 Hipóteses

Figura 9 — Hipóteses de partida e vereditos medidos.

```mermaid
flowchart TD
  p1["H1: perfis agroecológicos"] --> m1["medida: agrupa por escala"]
  m1 --> r1["não confirmada neste recorte"]
  p2["H2: previsão melhor que o ano anterior"] --> m2["medida: modelo reportado vs persistência"]
  m2 --> r2["não confirmada: MAE menor ou igual na persistência"]
  p3["H3: consulta fundamentada na tabela"] --> m3["medida: catálogo fechado"]
  m3 --> r3["parcialmente sustentada: funciona no catálogo; sem avaliação externa"]
```

H1 e H2 não se confirmam neste recorte. H3 é parcialmente sustentada: o sistema funciona no catálogo fechado com número citado; a generalização a frases não escritas pelo autor permanece não avaliada.

## 5.6 Limitações e ameaças à validade

Seleção de K por silhueta in-sample sobre variáveis de cauda pesada favorece partições por escala. O split temporal é único; a validação usa dois anos; o teste de seis anos inclui choques (2020 e a geada de 2021 no café), sem intervalos de confiança por bootstrap. A chave municipal por nome e UF admite homônimos e mudanças de toponímia. A avaliação do chat usa rótulos do autor. Arábica e canephora têm features completas só em 2017–2019. Transformações logarítmicas, escalonadores robustos, janelas expansivas e avaliação externa do chat ficam como trabalhos futuros.

# 6 Conclusão

A plataforma lê a PAM de Minas Gerais (2000–2025; 1.662 municípios; 259.272 linhas) e devolve agrupamento, previsão e consulta com número citado.

Quanto aos objetivos específicos, a engenharia de dados, o agrupamento, a predição com protocolo temporal e a consulta fundamentada foram entregues como sistema. Quanto às hipóteses: H1 não se confirma (eixo de escala; K = 2); H2 não se confirma (MAE da persistência menor ou igual nas seis culturas no modelo reportado; “perde” descreve soja, café total, arábica e cana, e “não superou” cobre também o empate em milho e canephora); H3 é parcialmente sustentada (validação funcional interna, sem avaliador externo). O R² pooled elevado não altera essa leitura.

A contribuição técnica é a plataforma integrada. A contribuição metodológica é o protocolo: R² pooled alto não é sinal de safra intra-municipal, e o número citado é o da tabela. Os limites de generalização são a fonte única, a cobertura desigual, a ausência de clima e preço e a falta de avaliação externa do chat.

Trabalhos futuros incluem chave pelo código IBGE, deflação do valor, bootstrap por município, validação em janela expansiva, frases externas no chat, e exploração de log ou RobustScaler no agrupamento. Clima e preço permanecem fora deste recorte.

# 7 Referências

APARECIDO, L. E. de O.; ROLIM, G. de S. Forecasting of the annual yield of Arabic coffee using water deficiency. Pesquisa Agropecuária Brasileira, Brasília, v. 53, n. 12, p. 1299-1310, 2018.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. NBR 14724: informação e documentação — trabalhos acadêmicos. Rio de Janeiro: ABNT, 2011.

BALTAGI, B. H. Econometric analysis of panel data. 6. ed. Cham: Springer, 2021.

BERGMEIR, C.; BENÍTEZ, J. M. On the use of cross-validation for time series predictor evaluation. Information Sciences, v. 191, p. 192-213, 2012.

CERQUEIRA, V.; TORGO, L.; MOZETIČ, I. Evaluating time series forecasting models: an empirical study on performance estimation methods. Machine Learning, v. 109, p. 1997-2028, 2020.

CHEN, T.; GUESTRIN, C. XGBoost: a scalable tree boosting system. In: ACM SIGKDD INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING, 22., 2016, San Francisco. Proceedings [...]. New York: ACM, 2016. p. 785-794.

DAVIES, D. L.; BOULDIN, D. W. A cluster separation measure. IEEE Transactions on Pattern Analysis and Machine Intelligence, v. 1, n. 2, p. 224-227, 1979.

ESTER, M. et al. A density-based algorithm for discovering clusters in large spatial databases with noise. In: INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING, 2., 1996, Portland. Proceedings [...]. Palo Alto: AAAI Press, 1996. p. 226-231.

FREITAS, C. H. de; COELHO, R. D.; COSTA, J. de O.; SENTELHAS, P. C. Smart coffee: machine learning techniques for estimating arabica coffee yield. AgriEngineering, v. 6, n. 4, p. 4925-4942, 2024.

HASTIE, T.; TIBSHIRANI, R.; FRIEDMAN, J. The elements of statistical learning: data mining, inference, and prediction. 2. ed. New York: Springer, 2009.

HYNDMAN, R. J.; ATHANASOPOULOS, G. Forecasting: principles and practice. 3. ed. Melbourne: OTexts, 2021.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. Censo Agropecuário 2017. Rio de Janeiro: IBGE, 2019.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. Produção Agrícola Municipal. Rio de Janeiro: IBGE, 2026. Tabela SIDRA 5457.

INSTITUTO FEDERAL DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA DO TRIÂNGULO MINEIRO. Guia para normalização de trabalhos acadêmicos do IFTM. Uberaba: IFTM, 2024.

JAIN, A. K. Data clustering: 50 years beyond K-means. Pattern Recognition Letters, v. 31, n. 8, p. 651-666, 2010.

JI, Z. et al. Survey of hallucination in natural language generation. ACM Computing Surveys, v. 55, n. 12, article 248, p. 1-38, 2023.

LEWIS, P. et al. Retrieval-augmented generation for knowledge-intensive NLP tasks. In: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 33., 2020. Proceedings [...]. [S. l.]: Curran Associates, 2020. p. 9459-9474.

MACQUEEN, J. Some methods for classification and analysis of multivariate observations. In: BERKELEY SYMPOSIUM ON MATHEMATICAL STATISTICS AND PROBABILITY, 5., 1967, Berkeley. Proceedings [...]. Berkeley: University of California Press, 1967. p. 281-297.

ROUSSEEUW, P. J. Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, v. 20, p. 53-65, 1987.

VAN KLOMPENBURG, T.; KASSAHUN, A.; CATAL, C. Crop yield prediction using machine learning: a systematic literature review. Computers and Electronics in Agriculture, v. 177, article 105709, 2020.

WILKINSON, M. D. et al. The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data, v. 3, article 160018, 2016.

---

# Apêndice A — Reprodução

Sequência completa de execução, do dado bruto à interface funcional:

1. `docker compose up -d`
2. `alembic upgrade head`
3. `python -m etl.pipeline`
4. `python -m db.loaders`
5. `python -m ml.features`
6. `python -m ml.clustering`
7. `python -m ml.prediction`
8. `python -m rag.pipeline`
9. `streamlit run app/main.py`

Os números do Capítulo 5 devem ser lidos nos `report.json` arquivados citados no texto; a reexecução dos comandos pode gerar novo `run_id` sem alterar o protocolo.

---

# Parecer de revisão

Material de trabalho. Não entra no corpo exportado. Avalia o estado após a rodada de melhoria textual de novembro de 2026.

As contradições priorizadas foram alinhadas: dois caminhos de consulta na seção 4.7; predição reportada como results-v6 com seleção em 2018–2019 (ajuste ≤ 2017); features_ml em 9.972 e amostra de MG pela coluna Usados; chave município–ano–cultura; sentinelas em três linhas; MAE com empate explícito. Resíduos de revisão (“divergência entre seções”, “veredito ausente”) foram removidos. Justificativa, delimitação, hipóteses H1–H3, trabalhos relacionados, limitações (5.6) e Apêndice A foram acrescentados. A linguagem foi elevada a registro impessoal, com princípios antes de ferramentas.

Itens que permanecem fora do texto ou dependem do orientador: data e nomes da folha de aprovação; avaliação externa do chat (0 frases em `docs/cp6-rag/externas/perguntas.txt`); novos experimentos (bootstrap, log/RobustScaler).
