# Aquele Trem

Fonte de trabalho a partir da transcrição de `Trabalho_andre.silva - Google Docs.pdf` (1º de novembro de 2026). Conteúdo revisado para as execuções vigentes: agrupamento `docs/cp4-clustering/results-v5/report.json` e predição `docs/cp5-prediction/results-v6/report.json` (ADR 011, teste 2020–2025).

O teste de sensibilidade do agrupamento está em `docs/cp4-clustering/results-v6/` (ADR 013). A partição principal continua sendo a v5.

Formato de trabalho, sem modelo visual do IFTM. Os comentários do orientador foram incorporados: catálogo de perguntas e referências no corpo.

Autor: André Luiz Vicente Silva. Orientador: Carlos Magno Queiroz. Coorientador: Clarimundo Machado Jr. IFTM, Campus Uberlândia Centro, 2026.

Folha de aprovação ainda com data “XX de xxxxxxxxxx de 2026” e dois convites “Prof. Dr. Nome Completo, IFTM”.

Título: Aquele Trem: Plataforma Inteligente para Análise, Agrupamento e Predição da Produção Agrícola Municipal de Minas Gerais utilizando técnicas de Inteligência Artificial.

---

# Resumo

A agricultura no estado de Minas Gerais apresenta uma vasta complexidade de dados, o que demanda ferramentas para a leitura da Produção Agrícola Municipal (PAM) do IBGE. Este trabalho desenvolveu a plataforma "Aquele Trem", voltada à análise, ao agrupamento e à predição da produção agrícola municipal mineira com a tabela SIDRA 5457, anos 2000–2025, seis culturas: soja, milho, cana-de-açúcar, café total, café arábica e café canephora. O painel do Sudeste tem 1.662 municípios e 259.272 linhas. O objetivo foi integrar engenharia de dados, K-Means, DBSCAN, modelos de regressão e um chat que consulta a tabela por ferramentas, sem o modelo de linguagem escrever SQL. O agrupamento vigente (results-v5) escolheu K = 2 nas seis culturas e separou escala, não zona agroecológica. No teste 2020–2025 (results-v6, ADR 011), o modelo reportado não superou a persistência em MAE. Café total e café arábica melhoraram o RMSE, com MAE ainda pior e treino útil da arábica só em 2017–2019. O chat responde um catálogo fechado de perguntas sobre produção, ranking, comparação, cluster e backtest, e recusa clima, preço e ano fora de 2000–2025. A contribuição é o protocolo honesto: R² pooled alto não é sinal de safra, e o número do chat é o da tabela.

Palavras-chave: inteligência artificial; aprendizado de máquina; agronegócio; minas gerais; recuperação aumentada por geração.

# Abstract

This work built the Aquele Trem platform to analyze, cluster, and query municipal agricultural production in Minas Gerais from the IBGE PAM table SIDRA 5457, years 2000–2025. Crops are soybeans, corn, sugarcane, total coffee, arabica, and canephora. The Southeast panel has 1,662 municipalities and 259,272 rows. K-Means selected K = 2 for every crop and separated scale, not agroecological zone. On the 2020–2025 test, the reported model did not beat persistence on MAE. Total coffee and arabica improved RMSE, while MAE remained worse, and arabica has usable training years only in 2017–2019. The chat answers a closed catalog from SQL tools. The language model does not write SQL. Climate, prices, and years outside 2000–2025 are refused. The contribution is the evaluation protocol: a high pooled R² is not a harvest signal, and a cited number is the table value.

Keywords: artificial intelligence; machine learning; agribusiness; minas gerais; retrieval-augmented generation.

# 1 Introdução

A agricultura é um dos pilares de Minas Gerais, com liderança no café e participação relevante em soja, milho e cana-de-açúcar. A leitura municipal dessa produção depende da Pesquisa Agrícola Municipal (PAM) do IBGE, tabela SIDRA 5457 (IBGE, 2026). Este trabalho constrói uma plataforma que agrupa municípios, compara a previsão com a persistência e responde um catálogo de perguntas com o número da tabela.

A plataforma “Aquele Trem” cobre 2000–2025. As culturas são soja, milho, cana-de-açúcar, café total, café arábica e café canephora. O painel do Sudeste tem 1.662 municípios e 259.272 linhas (1.662 × 6 × 26).

O problema é como agrupamento, modelos preditivos e consulta em linguagem natural ajudam a ler essa série. A hipótese de partida era que os municípios formam perfis agrícolas distintos, que esses perfis permitem previsões melhores do que repetir o ano anterior, e que a consulta em linguagem natural acompanha esse resultado. O que se mede é mais estreito. O agrupamento vigente separa escala. O modelo reportado não ganha da persistência em MAE. O chat responde um catálogo fechado.

O objetivo geral é a plataforma integrada. Os objetivos específicos são a engenharia de dados da PAM, o agrupamento por cultura, a predição com avaliação temporal e a consulta com número citado. O chat responde produção, série, variação, ranking, comparação, total estadual, participação, cluster, backtest da previsão e cobertura, para município de Minas Gerais, as seis culturas e os anos 2000–2025. Recusa clima, preço, mercado, município de outro estado e ano a partir de 2026. Os moldes estão em `docs/tcc/perguntas.md`.

Lewis et al. (2020) definem a recuperação aumentada por geração. Aqui o número não vem do texto recuperado. Vem de uma ferramenta SQL, e o modelo só narra fatos já calculados (ADR 007).

# 2 Referencial teórico

## 2.1 A PAM em Minas Gerais

A PAM é a pesquisa anual do IBGE sobre a lavoura municipal (IBGE, 2026). A série usada vai de 2000 a 2025 e traz área plantada, área colhida, quantidade produzida, rendimento médio e valor da produção. O extrato não traz código de município. A identidade é o par nome e UF. O Censo Agropecuário 2017 descreve a estrutura dos estabelecimentos e não substitui a série anual da PAM (IBGE, 2019).

## 2.2 Agrupamento

K-Means parte de um número fixo de grupos e minimiza a distância ao centroide (MacQueen, 1967). DBSCAN forma grupos por densidade e pode marcar ruído (Ester et al., 1996). A silhueta compara coesão e separação (Rousseeuw, 1987). O índice Davies-Bouldin compara dispersão e distância entre centros (Davies; Bouldin, 1979). Neste trabalho o K é o maior Silhouette entre 2 e 10, na mesma matriz que depois é reportada. Essa silhueta é in-sample.

## 2.3 Predição em painel

A persistência, ŷ(t) = y(t−1), é o baseline ingênuo (Hyndman; Athanasopoulos, 2021). O XGBoost ajusta árvores em sequência (Chen; Guestrin, 2016). MAE e RMSE medem erro em toneladas. O R² pooled pode ser alto só porque os municípios têm tamanhos diferentes. O R² within, depois de tirar a média do município, diz se o modelo acompanha o ano. O modelo reportado é o de menor RMSE em 2018–2019, não o de menor RMSE no teste 2020–2025 (ADR 011).

## 2.4 Consulta com número citado

Lewis et al. (2020) recuperam trechos para o modelo não responder só de memória. Neste sistema a tonelada não vem do trecho. Um parser de regras escolhe a ferramenta, a ferramenta executa SQL com parâmetros e o modelo só redige a frase com os fatos já devolvidos. Se a frase traz um número que não está na ferramenta, ela é omitida.

# 3 Metodologia

A pesquisa é aplicada, quantitativa e experimental, sobre a PAM de Minas Gerais, 2000–2025. A única fonte é a tabela SIDRA 5457. A carga também guarda São Paulo, Rio de Janeiro e Espírito Santo. O café total já inclui arábica e canephora. Somar os três conta a lavoura duas vezes.

Python 3.12 executa o ETL, os modelos e a interface Streamlit. PostgreSQL 16 guarda o painel. Scikit-learn e XGBoost ajustam agrupamento e predição. O pgvector guarda o glossário. Não há API FastAPI nem interface React na execução entregue.

O CSV largo vira painel longo. O traço vira zero. Dois ou três pontos viram nulo. O filtro regional fica no Sudeste. O Parquet tem 259.272 linhas. A matriz vigente de agrupamento tem seis colunas. O K-Means escolhe o K de maior Silhouette entre 2 e 10. A predição treina com ano ≤ 2019, escolhe o modelo pelo RMSE de 2018–2019 e mede o teste em 2020–2025. O chat traduz a frase para uma intenção e cita a linha. O modelo de linguagem não escreve SQL (ADR 007). Outro pesquisador repete o estudo com os comandos da seção 4.8, as ADRs e os `report.json` arquivados.

# 4 Desenvolvimento

Este capítulo descreve como a plataforma Aquele Trem foi construída na prática. Enquanto a Metodologia (Capítulo 3) apresenta o desenho geral da pesquisa, aqui detalham-se as decisões de implementação, os módulos desenvolvidos e o encadeamento entre eles de modo que outro pesquisador possa compreender o caminho percorrido e, com os mesmos dados e instruções de execução, reproduzir o sistema.

O desenvolvimento foi organizado em checkpoints sequenciais (CP0 a CP8), cada um fechando uma entrega verificável antes de avançar para a etapa seguinte. Essa abordagem incremental permitiu validar hipóteses parcialmente, por exemplo, a qualidade dos agrupamentos antes de alimentar o módulo de consulta em linguagem natural e reduzir o risco de acumular erros estruturais ao longo do pipeline.

## 4.1 Visão geral da arquitetura

A arquitetura adotada segue um fluxo em camadas: os dados brutos da PAM/IBGE passam por extração e normalização; são persistidos em banco relacional; alimentam pipelines de engenharia de features, agrupamento e predição; e, por fim, são convertidos em documentos semânticos para o sistema RAG e expostos na interface web.

Figura 1 — Arquitetura geral da plataforma. O PDF indica a figura e não traz a legenda descritiva além do título.

A única fonte de dados do sistema é a tabela SIDRA 5457 do IBGE, exportada em formato wide (`data/ibge_pam_raw_dataset.csv`), que unifica lavouras temporárias e permanentes para o período de 2000 a 2025. O recorte analítico principal concentra-se em Minas Gerais, embora o ETL também processe os demais estados do Sudeste (SP, RJ e ES) para manter consistência regional na base.

A stack tecnológica consolidada no repositório é:

| Camada | Tecnologias |
| --- | --- |
| Linguagem | Python 3.12 |
| Processamento | Pandas, Polars |
| Persistência | PostgreSQL 16 + extensão pgvector |
| Modelagem | Scikit-learn, XGBoost |
| RAG | LlamaIndex, embeddings OpenAI |
| Backend de dados | SQLAlchemy, Alembic, Pydantic |
| Interface | Streamlit, Plotly, Folium |

Durante o planejamento inicial, cogitou-se uma interface em React com API FastAPI. Na execução do TCC, optou-se pelo Streamlit por permitir integrar visualizações, mapas e chat em um único aplicativo Python, acelerando a entrega da plataforma integrada sem sacrificar a conexão direta com os pipelines de ciência de dados. O núcleo analítico — ETL, banco, ML e RAG — permanece independente da camada de apresentação.

## 4.2 Engenharia de dados (ETL)

O pipeline de extração, transformação e carga (ETL) constitui o alicerce de todo o sistema. Sem dados padronizados e auditáveis, os modelos de agrupamento e predição perderiam consistência e rastreabilidade.

### 4.2.1 Extração da tabela SIDRA 5457

O arquivo bruto do IBGE apresenta estrutura wide: cada bloco de colunas corresponde a uma variável agrícola (área plantada, área colhida, quantidade produzida, rendimento médio e valor da produção), identificada pelo marcador `Variável -` no cabeçalho. O extrator (`etl/extractors/sidra_5457.py`) detecta essas seções automaticamente e converte o dataset para formato longo, com uma linha por combinação município–ano–cultura–variável.

As seis culturas consideradas são: soja, milho, cana-de-açúcar, café (total), café arábica e café canephora. As cinco variáveis numéricas extraídas alimentam todas as etapas posteriores.

### 4.2.2 Tratamento de qualidade

O IBGE utiliza sentinelas para indicar ausência ou confidencialidade de dados. O módulo de transformação (`etl/transformers/sentinels.py`) aplica as seguintes regras:

| Sentinela no CSV | Tratamento |
| --- | --- |
| `-` | Convertido para 0.0 (ausência de produção) |
| `..` | Convertido para None (dado confidencial) |
| `...` | Convertido para NaN (não aplicável) |

Após a limpeza, aplica-se filtro regional para os quatro estados do Sudeste (`etl/transformers/region_filter.py`). O resultado é exportado em Parquet (`data/processed/pam_sudeste.parquet`), totalizando 259.272 linhas, acompanhado de relatório de qualidade em JSON.

### 4.2.3 Execução

O pipeline é determinístico e coberto por 13 testes automatizados em `tests/etl/`, garantindo que alterações futuras não quebrem o contrato de dados esperado pelos módulos subsequentes.

```text
python -m etl.pipeline
```

## 4.3 Camada de persistência

Os dados normalizados são carregados em PostgreSQL com a extensão pgvector, que armazena embeddings semânticos para o RAG. O esquema relacional (`db/models/`) contempla as seguintes entidades principais:

| Tabela | Finalidade |
| --- | --- |
| municipios | Cadastro IBGE dos municípios (1.662 no Sudeste) |
| culturas | Catálogo das seis culturas analisadas |
| producao_agricola | Série temporal municipal (259.272 registros) |
| features_ml | Indicadores agregados por município e cultura |
| clusters | Resultados de agrupamento (K-Means e DBSCAN) |
| predicoes | Previsões por modelo, município, cultura e ano |
| documentos_rag | Textos analíticos e vetores para busca semântica |

As migrações são versionadas com Alembic; a carga é idempotente (`python -m db.loaders`), permitindo reexecutar o processo sem duplicar registros. O índice HNSW em `documentos_rag.embedding` acelera a busca por similaridade vetorial no fluxo RAG.

A infraestrutura local é provisionada via Docker Compose (`docker compose up -d`), com variáveis de ambiente centralizadas em `.env`, seguindo o princípio twelve-factor de configuração externa ao código.

## 4.4 Engenharia de features

Antes do agrupamento, cada par município–cultura recebe um perfil numérico consolidado a partir da série histórica 2000–2024 (`ml/features/compute.py`). As features calculadas são:

| Feature | Descrição | Fórmula |
| --- | --- | --- |
| produtividade_media | Rendimento médio histórico | Média de rendimento_medio |
| cagr | Taxa composta de crescimento | exp(β) − 1, com β da regressão OLS log-linear sobre anos com produção positiva |
| volatilidade | Oscilação da produção | Desvio-padrão amostral de quantidade_produzida |
| cv | Estabilidade relativa | σ / μ da produção (coeficiente de variação) |
| area_media | Escala de plantio | Média de area_plantada |
| valor_medio | Valor econômico médio | Média de valor_producao |

A escolha do CAGR por regressão log-linear (em vez de comparação pontual entre primeiro e último ano) foi documentada na ADR 001, por ser mais robusta a anos atípicos na série. O resultado são aproximadamente 9.972 linhas em `features_ml`, das quais cerca de 6.858 referem-se a municípios de Minas Gerais com features completas para clustering.

## 4.5 Módulo de agrupamento (clustering)

O agrupamento segmenta municípios mineiros em perfis produtivos semelhantes, cultura a cultura. O pipeline (`python -m ml.clustering`) executa dois algoritmos em paralelo para cada uma das seis culturas:

- K-Means: algoritmo principal. As features são padronizadas (StandardScaler); o número de clusters k é selecionado entre 2 e 10 pelo maior Silhouette Score. A curva de inércia (método do cotovelo) é registrada no relatório para auditoria.
- DBSCAN: abordagem complementar baseada em densidade. Realiza-se busca em grade sobre os hiperparâmetros eps e min_samples, descartando configurações com mais de 15% de pontos classificados como ruído.

As métricas de validação incluem Silhouette Score, índice Davies-Bouldin e Calinski-Harabasz. Diagnósticos adicionais registram variância explicada pelo PCA, alertas de multicolinearidade (PC1 > 60%) e cobertura municipal. Os resultados são persistidos na tabela `clusters` e exportados em `data/processed/clustering/report.json`, com visualizações interativas PCA e t-SNE em HTML (Plotly).

Municípios com features incompletas são excluídos por cultura; a taxa de exclusão varia conforme a distribuição geográfica de cada lavoura em MG — aspecto discutido com mais detalhe no Capítulo 5.

## 4.6 Módulo de predição

O módulo preditivo estima a `quantidade_produzida` futura por município e cultura (`python -m ml.prediction`). A validação respeita a natureza temporal dos dados: treino com anos ≤ 2019 e teste com 2020–2025, sem embaralhamento da série.

Foram implementados cinco modelos comparativos:

| Modelo | Papel |
| --- | --- |
| Regressão Linear | Baseline interpretável |
| Ridge | Baseline regularizado |
| XGBoost | Modelo não linear com tuning de max_depth e n_estimators |
| Persistência | Baseline ingênuo: ŷ = y(t−1) |
| linear_within | Exploração de efeito fixo municipal |

As features evoluíram em quatro versões do pipeline (v1 a v4), culminando em um conjunto de 12 variáveis: defasagens temporais (lags 1–3), médias móveis, ano, variação percentual, defasagens de variáveis PAM exógenas (area_plantada, area_colhida, rendimento_medio) e baseline municipal. A versão final (v4) incorpora forward-fill nas variáveis PAM para mitigar lacunas pontuais.

As métricas registradas são MAE, RMSE, R² pooled e R² within — esta última mede a capacidade preditiva intra-município, descontando diferenças de escala entre cidades. Os resultados são persistidos em `predicoes` (70.620 linhas na execução v4) e documentados em `docs/cp5-prediction/`.

## 4.7 Sistema RAG e chatbot analítico

A etapa de Recuperação Aumentada por Geração (RAG) transforma os resultados estruturados em conhecimento consultável em linguagem natural. O fluxo implementado segue a arquitetura clássica de RAG.

Figura — Fluxo de consulta RAG. O PDF indica a figura e não descreve o desenho.

### 4.7.1 Geração de documentos

Para cada par (município, cultura) com produção positiva em MG, o gerador (`rag/documents/generator.py`) compõe um texto analítico estruturado contendo:

- produção média e período com dados disponíveis;
- tendência de crescimento (CAGR);
- classificação de estabilidade (estável, moderada ou volátil, derivada do CV);
- cluster K-Means atribuído;
- previsão do melhor modelo para o ano de teste.

### 4.7.2 Indexação e consulta

Os documentos são convertidos em embeddings pelo modelo `text-embedding-3-small` (1.536 dimensões) e armazenados em `documentos_rag` com índice HNSW. A orquestração da consulta utiliza LlamaIndex (`rag/query/engine.py`), com geração de resposta via `gpt-4o-mini` ou `gemini-1.5-flash`, configurável por variável de ambiente. O sistema foi desenhado para responder perguntas como:

- Qual a tendência da soja em Uberlândia?
- Em qual cluster está Patrocínio para café arábica?
- Qual a previsão de milho para 2024 em determinado município?
- Compare a estabilidade de produção entre municípios de uma região.

Cada resposta inclui referência às fontes recuperadas, permitindo rastreabilidade, requisito fundamental em contexto acadêmico e de tomada de decisão.

## 4.8 Interface web integrada

A plataforma web foi implementada em Streamlit (`streamlit run app/main.py`) com quatro telas:

| Tela | Funcionalidade |
| --- | --- |
| Dashboard | Mapa de MG (Folium) colorido por cluster, com filtros de cultura e algoritmo |
| Análise Municipal | Série histórica e curva de previsão (Plotly) por município |
| Clusters | Tabela detalhada de agrupamentos e features dos centroides |
| Chat RAG | Interface conversacional com histórico de mensagens |

As consultas ao banco são encapsuladas em `app/queries/`, separando a lógica de apresentação do acesso a dados. A interface consome diretamente as tabelas `clusters`, `predicoes` e `documentos_rag`, garantindo que visualizações e chat reflitam os mesmos resultados dos pipelines de ML.

## 4.9 Organização do repositório e reprodutibilidade

Todo o código-fonte está organizado em módulos Python independentes, com testes espelhando a estrutura de diretórios (`tests/`). A reprodutibilidade é garantida por:

- `RANDOM_STATE = 42` centralizado em `ml/constants.py`;
- versionamento de resultados em `docs/cp{N}-*/results-v*/`;
- decisões de projeto documentadas em ADRs (`docs/decisions/`);
- CI no GitHub Actions (lint, typecheck, testes).

A sequência completa de execução, do dado bruto à interface funcional, é:

1. `docker compose up -d`
2. `alembic upgrade head`
3. `python -m etl.pipeline`
4. `python -m db.loaders`
5. `python -m ml.features`
6. `python -m ml.clustering`
7. `python -m ml.prediction`
8. `python -m rag.pipeline`
9. `streamlit run app/main.py`

# 5 Resultados e discussão

Os números deste capítulo vêm de duas execuções arquivadas. O agrupamento principal é `docs/cp4-clustering/results-v5/report.json` (`run_id` `bb80da1c-965e-4fa3-a3d3-7d16d298a1c9`). A predição é `docs/cp5-prediction/results-v6/report.json` (`run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`, gerado em 2026-10-24). A silhueta é in-sample, na mesma matriz que escolheu o K.

## 5.1 Cobertura

Minas Gerais entra com 853 municípios. Em toda cultura da v5, usados mais descartados somam 853. O descarte mistura município que não produz com município cuja série não fecha a fórmula.

| Cultura | Usados | Descartados | K | Silhouette K-Means | Davies-Bouldin | PC1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | 310 | 543 | 2 | 0,724 | 0,620 | 0,591 |
| Milho | 850 | 3 | 2 | 0,708 | 0,689 | 0,587 |
| Café total | 742 | 111 | 2 | 0,568 | 0,750 | 0,568 |
| Café arábica | 612 | 241 | 2 | 0,490 | 0,834 | 0,567 |
| Café canephora | 88 | 765 | 2 | 0,811 | 0,123 | 0,559 |
| Cana-de-açúcar | 832 | 21 | 2 | 0,767 | 0,620 | 0,559 |

Soja e canephora não representam o estado. PC1 fica entre 0,559 e 0,591. O aviso de multicolinearidade só dispara acima de 0,60, então a soja em 0,591 não acende o aviso.

## 5.2 O que o agrupamento separa

K = 2 nas seis culturas. O platô da silhueta é [2]. Os nomes automáticos são “Baixa escala / Baixa produtividade” e “Alta escala / Alta produtividade”. Na cana a ordem dos adjetivos inverte. O eixo é o mesmo.

O grupo alto é pequeno. Soja: 12 de 310. Milho: 29 de 850. Café total: 83 de 742. Arábica: 76 de 612. Cana: 23 de 832. Canephora: 1 de 88, Santa Rita do Itueto, com Silhouette 0,811. Essa silhueta descreve um ponto isolado. Sul de Minas e Zona da Mata não formam grupos próprios.

DBSCAN supera o K-Means em Silhouette em quatro culturas: milho, café total, arábica e cana. Na soja o K-Means fica à frente (0,724 contra 0,700). No canephora o K-Means fica muito à frente (0,811 contra 0,470). A frase “cinco de seis” não se sustenta nesta execução.

### 5.2.4 Teste sem as features de escala

A partição principal continua a v5, com as seis colunas. A v6 (`docs/cp4-clustering/results-v6/report.json`, `run_id` `bd276416-cf18-4d68-b931-dd01bcbf9a4a`, ADR 013) reagrupa só produtividade média, CAGR e CV. Área, valor e volatilidade em toneladas ficam de fora. O K continua saindo do maior Silhouette entre 2 e 10. A corrida não grava em `clusters` e a tela permanece na v5.

O K deixa de ser 2 em quatro culturas. Soja, café total, arábica e canephora ficam em 3. Milho e cana continuam em 2. A silhueta cai nas seis. Na soja ela vai de 0,724 para 0,557. No canephora, de 0,811 para 0,367. O terceiro grupo da soja, do café total e da arábica é um município com CAGR extremo: Monte Azul, Carvalhos e São João do Pacuí. Não é uma região.

O nome automático deixa de dizer “escala”. A área, lida depois e fora do ajuste, continua maior na mediana do grupo de maior produtividade: 1.995 ha contra 65 ha na soja e 641 ha contra 7 ha no café total. Não há grupo cuja mediana seja alta produtividade e baixa área. Sul de Minas, Triângulo Mineiro/Alto Paranaíba e Zona da Mata entram no mesmo grupo quando a cultura existe nas três. A v6 é o teste de sensibilidade. A v5 é a partição principal.

## 5.3 Predição no teste 2020–2025

O alvo é a quantidade produzida. O treino usa ano ≤ 2019. O modelo reportado é o de menor RMSE de validação em 2018–2019 (ADR 011). O teste é 2020–2025. A escolha pelo RMSE de teste, usada na v5 da predição, não é a reportada.

| Cultura | Modelo reportado | MAE do modelo (t) | MAE da persistência (t) | RMSE do modelo | RMSE da persistência | R² pooled | R² within do modelo | R² within da persistência |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | Ridge | 7.016,1 | 4.863,0 | 15.066,4 | 14.024,1 | 0,957 | 0,331 | −0,153 |
| Milho | Persistência | 2.193,7 | 2.193,7 | 10.712,1 | 10.712,1 | 0,854 | −0,683 | −0,683 |
| Café total | Ridge | 906,6 | 868,7 | 2.295,5 | 2.794,7 | 0,858 | −0,521 | −1,498 |
| Café arábica | XGBoost | 938,3 | 918,9 | 2.363,5 | 2.886,3 | 0,856 | −0,123 | −1,500 |
| Café canephora | Persistência | 106,8 | 106,8 | 354,1 | 354,1 | 0,908 | −0,030 | −0,030 |
| Cana-de-açúcar | Regressão linear | 14.263,3 | 12.182,3 | 74.526,7 | 73.472,3 | 0,982 | 0,123 | −0,048 |

A persistência ganha em MAE nas seis culturas no modelo reportado. A única vitória de MAE no teste é café total no XGBoost, 860,3 t contra 868,7 t da persistência. Esse modelo não é o reportado. O reportado do café total é o Ridge, com MAE 906,6 t. Café total e arábica melhoram o RMSE em 17,9% e 18,1%. Soja piora 7,4%. Cana piora 1,4%. Milho e canephora ficam em zero porque o modelo reportado é a persistência. O ganho de RMSE do café e da arábica aparece com o MAE ao lado, e o MAE ainda é pior. Arábica e canephora só têm feature completa em 2017–2019.

O R² within da persistência é negativo nas seis culturas, inclusive soja (−0,153) e cana (−0,048). O R² pooled alto descreve a diferença de tamanho entre municípios. A frase “sinal preditivo real” não descreve este teste.

## 5.4 O que o chat responde

O caminho do número é parser, ferramenta SQL com parâmetros, número citado. O modelo de linguagem não escreve SQL. Sem chave de API o número ainda sai. Com chave, a narrativa só permanece se cada número da frase já estiver na ferramenta (ADR 007).

O catálogo responde, para município de Minas Gerais, as seis culturas, as cinco variáveis e os anos 2000–2025: valor de um ano, série, variação, ranking, comparação entre municípios, total do estado, participação, cluster, backtest da previsão e cobertura. Recusa clima, chuva, preço, mercado, recomendação de plantio, município de outro estado, ano fora de 2000–2025 e projeção depois de 2025. “O que já produzi de soja em Uberlândia?” é a série do município. Não existe conta de fazenda na PAM. “Qual produz mais café?” é ranking de municípios em Minas Gerais. “Café” sem variante é o total. Somar total, arábica e canephora conta a lavoura duas vezes.

A avaliação da v3 (`docs/cp6-rag/results-v3/eval_report.json`) tem 291 rótulos escritos no projeto. A fidelidade ponta a ponta foi medida nas 40 primeiras perguntas de valor pontual e deu 1,00. Esse 1,00 é acordo com o gabarito do autor. A v4 (`docs/cp6-rag/results-v4/eval_report.json`, 1º de novembro de 2026) mede o parser em 297 rótulos, ainda escritos no projeto, com acerto 1,00 de intenção, entidade, variável e período. O acordo da ferramenta com o SQL do gabarito cobre 134 consultas, entre elas comparação, cluster, ranking, previsão e CV, também 1,00. Não houve segunda pessoa. O arquivo `docs/cp6-rag/externas/perguntas.txt` tem 0 frases, então não há avaliação externa. A v4 não repetiu a fidelidade ponta a ponta das 40 perguntas e não apagou a v3.

## 5.5 Hipótese

A hipótese medida é esta: o sistema agrupa por escala, emite uma previsão e responde um catálogo. K = 2 nas seis na partição principal. Os nomes são baixa escala / baixa produtividade e alta escala / alta produtividade. Sul de Minas e Zona da Mata não se separam, nem quando a matriz tira a área. O modelo reportado não ganha da persistência em MAE. A hipótese de perfis agroecológicos e de aprendizado que supera o ano anterior não se confirma neste recorte.

# 6 Conclusão

A plataforma lê a PAM de Minas Gerais, anos 2000–2025, 1.662 municípios e 259.272 linhas, e devolve agrupamento, previsão e consulta com número citado. O agrupamento vigente separa escala. A previsão vigente perde da persistência em MAE no modelo que a regra de seleção escolheu. O chat responde o catálogo e recusa o que a tabela não tem.

O objetivo geral foi atingido como sistema. Não foi atingido como descoberta de perfis regionais nem como modelo que antecipa a safra melhor do que repetir o último ano. O R² pooled alto não muda essa leitura.

Trabalhos seguintes podem trocar a chave municipal para o código do IBGE, deflacionar o valor e medir o chat com frases que o autor não escreveu. Clima e preço ficam fora deste recorte.

# 7 Referências

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. NBR 14724: informação e documentação — trabalhos acadêmicos. Rio de Janeiro: ABNT, 2011.

CHEN, T.; GUESTRIN, C. XGBoost: a scalable tree boosting system. In: ACM SIGKDD INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING, 22., 2016, San Francisco. Proceedings [...]. New York: ACM, 2016. p. 785-794.

DAVIES, D. L.; BOULDIN, D. W. A cluster separation measure. IEEE Transactions on Pattern Analysis and Machine Intelligence, v. 1, n. 2, p. 224-227, 1979.

ESTER, M. et al. A density-based algorithm for discovering clusters in large spatial databases with noise. In: INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING, 2., 1996, Portland. Proceedings [...]. Palo Alto: AAAI Press, 1996. p. 226-231.

HYNDMAN, R. J.; ATHANASOPOULOS, G. Forecasting: principles and practice. 3. ed. Melbourne: OTexts, 2021.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. Censo Agropecuário 2017. Rio de Janeiro: IBGE, 2019.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. Produção Agrícola Municipal. Rio de Janeiro: IBGE, 2026. Tabela SIDRA 5457.

INSTITUTO FEDERAL DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA DO TRIÂNGULO MINEIRO. Guia para normalização de trabalhos acadêmicos do IFTM. Uberaba: IFTM, 2024.

LEWIS, P. et al. Retrieval-augmented generation for knowledge-intensive NLP tasks. In: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 33., 2020. Proceedings [...]. [S. l.]: Curran Associates, 2020. p. 9459-9474.

MACQUEEN, J. Some methods for classification and analysis of multivariate observations. In: BERKELEY SYMPOSIUM ON MATHEMATICAL STATISTICS AND PROBABILITY, 5., 1967, Berkeley. Proceedings [...]. Berkeley: University of California Press, 1967. p. 281-297.

ROUSSEEUW, P. J. Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, v. 20, p. 53-65, 1987.
