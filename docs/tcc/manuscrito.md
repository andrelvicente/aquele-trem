# Aquele Trem

Fonte de trabalho a partir da transcrição de `Trabalho_andre.silva - Google Docs.pdf` (1º de novembro de 2026). Conteúdo revisado para as execuções vigentes: agrupamento `docs/cp4-clustering/results-v5/report.json` e predição `docs/cp5-prediction/results-v6/report.json` (ADR 011, teste 2020–2025).

O experimento de agrupamento só com produtividade, CAGR e CV ainda não tem resultado. O parágrafo reservado está na seção 5.2.4.

Formato de trabalho, sem modelo visual do IFTM. Comentários do orientador estão em bloco, fora do parágrafo do autor.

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

> Comentário do orientador (também no sumário): André talvez seria esclarecedor citar no seu texto quais perguntas o sistema será capaz de responder.

A agricultura constitui um dos principais pilares econômicos e sociais de Minas Gerais, estado que se destaca nacionalmente pela liderança na produção de café e pela expressiva participação em culturas como soja, milho e cana-de-açúcar. Nesse contexto, a gestão eficiente do agronegócio demanda análises fundamentadas em dados históricos confiáveis, especialmente aqueles provenientes da Pesquisa Agrícola Municipal (PAM) do Instituto Brasileiro de Geografia e Estatística. Entretanto, o crescimento contínuo do volume de informações agrícolas dificulta a transformação desses dados em conhecimento estratégico acessível para produtores rurais, pesquisadores e gestores públicos. Dessa forma, surge a necessidade de ferramentas capazes não apenas de armazenar grandes volumes de dados, mas também de interpretá-los de maneira inteligente, integrando inovação tecnológica e suporte à tomada de decisão no setor agrícola.

Esta monografia apresenta o desenvolvimento da plataforma “Aquele Trem”, um sistema inteligente voltado à análise, segmentação, predição e consulta semântica de dados da produção agrícola municipal de Minas Gerais no período de 2001 a 2024. A proposta integra técnicas de Engenharia de Dados, Mineração de Dados e Inteligência Artificial (IA) para automatizar a identificação de padrões, tendências e perfis produtivos presentes nas séries históricas agrícolas do estado.

O problema central da pesquisa consiste em investigar como técnicas de aprendizado de máquina e Recuperação Aumentada por Geração (Retrieval-Augmented Generation – RAG) podem contribuir para a análise inteligente de dados agrícolas municipais. Parte-se da hipótese de que a aplicação de algoritmos de clustering permite segmentar municípios em perfis produtivos distintos, possibilitando a geração de previsões agrícolas e consultas analíticas em linguagem natural.

O objetivo geral do trabalho é desenvolver uma plataforma integrada capaz de processar séries históricas agrícolas para fornecer análises descritivas, agrupamentos inteligentes e previsões relacionadas à dinâmica produtiva dos municípios mineiros. Para atingir esse objetivo, a pesquisa contempla etapas de coleta, padronização e tratamento dos dados da PAM/IBGE ( ), bem como a implementação de modelos preditivos e de um chatbot analítico baseado em RAG ( ). Diferentemente de ferramentas estritamente estatísticas, a solução proposta prioriza a interpretabilidade dos resultados e a aproximação entre tecnologias de IA e usuários do setor agrícola, permitindo que consultas complexas sejam respondidas de forma contextualizada e acessível.

A relevância deste estudo está associada ao potencial da ciência de dados aplicada ao agronegócio regional. Ao transformar décadas de registros históricos em indicadores analíticos e perfis produtivos municipais, a plataforma “Aquele Trem” pode auxiliar produtores, pesquisadores e gestores na tomada de decisões mais estratégicas e fundamentadas. Além disso, o projeto contribui para a democratização do acesso a tecnologias de Inteligência Artificial, facilitando a exploração de tendências temporais e espaciais que frequentemente permanecem ocultas em bases de dados extensas e complexas. Espera-se, assim, que este trabalho contribua para o fortalecimento da análise inteligente de dados agrícolas em Minas Gerais, promovendo avanços tecnológicos em um setor de elevada relevância econômica e social.

> Comentário do orientador (repetido ao fim da introdução): André talvez seria esclarecedor citar no seu texto quais perguntas o sistema será capaz de responder.

# 2 Referencial teórica

O título desta seção no PDF está como “REFERENCIAL TEÓRICA”.

> Comentário do orientador (no sumário e ao fim do capítulo): O referencial teórico precisa conter referências para demonstrar de fato o embasamento teórico do assunto abordado. Insira referências no texto e as acrescente nas referências bibliográficas.

O referencial teórico constitui a base fundamental para a compreensão das técnicas e contextos que sustentam o desenvolvimento da plataforma "Aquele Trem", permitindo situar a pesquisa no cenário tecnológico e científico atual. Esta seção aborda os conceitos de análise de dados agrícolas, mineração de dados, aprendizagem de máquina e a técnica de Recuperação Aumentada por Geração (RAG).

## 2.1 O agronegócio em Minas Gerais e a pesquisa PAM/IBGE

A agricultura mineira é caracterizada por uma diversidade produtiva que exige monitoramento contínuo para a manutenção de sua competitividade. A principal fonte de dados para o estudo da realidade agrícola municipal é a Produção Agrícola Municipal (PAM), realizada anualmente pelo Instituto Brasileiro de Geografia e Estatística (IBGE).

A série histórica da PAM, abrangendo o período de 2001 a 2024, fornece indicadores essenciais sobre área plantada, produtividade e valor da produção de culturas como café, soja, milho e cana-de-açúcar. A análise desses registros permite identificar padrões temporais e espaciais necessários para o planejamento estratégico do setor.

## 2.2 Mineração de dados e aprendizado de máquina no campo

A mineração de dados (Data Mining) é definida como o processo de extração de conhecimento implícito e útil a partir de grandes volumes de dados. No contexto agrícola, essas técnicas são aplicadas para transformar registros brutos do IBGE em perfis analíticos estruturados.

O aprendizado de máquina (Machine Learning) complementa essa abordagem ao fornecer algoritmos capazes de aprender com os dados históricos e gerar modelos para agrupamento e predição. De acordo com a literatura da área, o uso de ferramentas como Pandas e Scikit-learn é padrão na indústria para a implementação de pipelines eficientes de engenharia de dados.

## 2.3 Agrupamento (clustering) de perfis agrícolas

O agrupamento é uma técnica de aprendizado não supervisionado que busca segmentar dados em grupos (clusters) baseados em similaridades. Para o mapeamento dos municípios mineiros, o algoritmo K-Means destaca-se como o método principal para a identificação de perfis produtivos semelhantes, utilizando variáveis como produtividade média e volatilidade.

Complementarmente, o algoritmo DBSCAN pode ser utilizado para a detecção de anomalias e agrupamentos baseados em densidade. A avaliação da qualidade desses grupos é realizada por métricas técnicas como o Silhouette Score e o índice Davies-Bouldin.

## 2.4 Modelagem preditiva de séries temporais

A predição agrícola municipal baseia-se na análise de séries temporais para estimar volumes de produção futuros. Enquanto a Regressão Linear oferece uma base estatística clássica e interpretável, algoritmos modernos como o XGBoost permitem capturar relações não lineares complexas nos dados da PAM.

A eficácia desses modelos é mensurada por indicadores de erro como o Erro Médio Absoluto (MAE) e o Erro Quadrático Médio (RMSE), além do coeficiente de determinação (R²).

## 2.5 Recuperação aumentada por geração (RAG) e NLP

O Processamento de Linguagem Natural (NLP) permite que sistemas inteligentes interajam com usuários humanos de forma fluida. A técnica de Recuperação Aumentada por Geração (RAG) representa uma evolução ao unir a capacidade de resposta contextual de Modelos de Linguagem de Grande Escala (LLMs) à precisão de bases de dados externas.

No sistema "Aquele Trem", o RAG utiliza bibliotecas como LlamaIndex e bancos vetoriais como pgvector para recuperar informações semânticas dos dados agrícolas mineiros e gerar respostas precisas e contextualizadas. Essa abordagem garante que o usuário obtenha insights analíticos por meio de consultas interativas, superando as limitações de dashboards puramente visuais.

# 3 Metodologia

Este capítulo descreve os procedimentos técnicos e as ferramentas utilizadas para o desenvolvimento da plataforma "Aquele Trem". A pesquisa caracteriza-se como um estudo aplicado, com abordagem quantitativa e experimental, focado no processamento de séries temporais agrícolas de Minas Gerais no período de 2001 a 2024.

## 3.1 Fontes de dados e área de estudo

A base de dados principal provém da Pesquisa de Produção Agrícola Municipal (PAM), disponibilizada pelo Instituto Brasileiro de Geografia e Estatística (IBGE). O recorte geográfico compreende todos os municípios do estado de Minas Gerais, focando nas culturas de soja, milho, cana-de-açúcar e café.

> Comentário do orientador: (indicar referências) (Quais dados serão trabalhados?)

## 3.2 Stack tecnológica

Para a implementação da plataforma, definiu-se uma arquitetura baseada em tecnologias modernas de Ciência de Dados e Inteligência Artificial, sendo elas:

- Processamento de Dados: bibliotecas Pandas e Polars para manipulação eficiente de grandes volumes de dados.
- Armazenamento: banco de dados relacional PostgreSQL com a extensão pgvector para armazenamento de vetores semânticos.
- Inteligência Artificial: Scikit-learn para algoritmos de base e XGBoost para modelagem preditiva avançada.
- Sistema RAG: framework LlamaIndex para orquestração da recuperação aumentada por geração.
- Backend: API desenvolvida com FastAPI, utilizando SQLAlchemy e Pydantic para garantir a integridade dos dados.
- Frontend: interface web interativa construída com React e TypeScript.

> Comentário do orientador: neste item você apenas citou o que vai ser usado e não detalhou o foco e o que será feito.

## 3.3 Etapas do desenvolvimento

O trabalho foi conduzido em quatro etapas sequenciais, detalhadas a seguir.

### 3.3.1 Engenharia de dados

Esta etapa compreende o pipeline de extração, tratamento e padronização das séries históricas. Foram realizados procedimentos de limpeza, remoção de inconsistências, normalização e feature engineering para a criação de indicadores como produtividade média e volatilidade anual.

### 3.3.2 Agrupamento (clustering)

Para a segmentação dos municípios, aplicou-se o algoritmo K-Means como técnica principal e o DBSCAN para análise comparativa de densidade. A qualidade dos agrupamentos é validada por meio das métricas Silhouette Score e índice Davies-Bouldin.

### 3.3.3 Modelagem preditiva

Nesta fase, desenvolveram-se modelos de regressão para estimar a produção agrícola futura. Comparou-se o desempenho da Regressão Linear com o algoritmo XGBoost, utilizando métricas de erro como o Erro Médio Absoluto (MAE), Raiz do Erro Quadrático Médio (RMSE) e o coeficiente de determinação (R²).

### 3.3.4 Implementação do sistema RAG e chatbot

A etapa final consiste na criação de um sistema de consulta em linguagem natural. Os dados estruturados são convertidos em representações vetoriais (embeddings) e indexados no banco vetorial. O fluxo de RAG permite que o chatbot analítico recupere informações contextuais da agricultura mineira para gerar respostas precisas e aplicáveis aos usuários.

> Comentário do orientador: Este texto 3.3 todo está muito simplificado para um texto de metodologia. Esta seção deve descrever o "caminho" percorrido para responder ao seu problema de pesquisa. Ela deve detalhar os métodos e técnicas utilizados para coletar e analisar os dados, permitindo que outro pesquisador replique o seu estudo.

# 4 Desenvolvimento

Este capítulo descreve como a plataforma Aquele Trem foi construída na prática. Enquanto a Metodologia (Capítulo 3) apresenta o desenho geral da pesquisa, aqui detalham-se as decisões de implementação, os módulos desenvolvidos e o encadeamento entre eles de modo que outro pesquisador possa compreender o caminho percorrido e, com os mesmos dados e instruções de execução, reproduzir o sistema.

O desenvolvimento foi organizado em checkpoints sequenciais (CP0 a CP8), cada um fechando uma entrega verificável antes de avançar para a etapa seguinte. Essa abordagem incremental permitiu validar hipóteses parcialmente, por exemplo, a qualidade dos agrupamentos antes de alimentar o módulo de consulta em linguagem natural e reduzir o risco de acumular erros estruturais ao longo do pipeline.

## 4.1 Visão geral da arquitetura

A arquitetura adotada segue um fluxo em camadas: os dados brutos da PAM/IBGE passam por extração e normalização; são persistidos em banco relacional; alimentam pipelines de engenharia de features, agrupamento e predição; e, por fim, são convertidos em documentos semânticos para o sistema RAG e expostos na interface web.

Figura 1 — Arquitetura geral da plataforma. O PDF indica a figura e não traz a legenda descritiva além do título.

A única fonte de dados do sistema é a tabela SIDRA 5457 do IBGE, exportada em formato wide (`data/ibge_pam_raw_dataset.csv`), que unifica lavouras temporárias e permanentes para o período de 2000 a 2024. O recorte analítico principal concentra-se em Minas Gerais, embora o ETL também processe os demais estados do Sudeste (SP, RJ e ES) para manter consistência regional na base.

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

Após a limpeza, aplica-se filtro regional para os quatro estados do Sudeste (`etl/transformers/region_filter.py`). O resultado é exportado em Parquet (`data/processed/pam_sudeste.parquet`), totalizando 249.300 linhas, acompanhado de relatório de qualidade em JSON.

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
| producao_agricola | Série temporal municipal (249.300 registros) |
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

O módulo preditivo estima a `quantidade_produzida` futura por município e cultura (`python -m ml.prediction`). A validação respeita a natureza temporal dos dados: treino com anos ≤ 2019 e teste com 2020–2024, sem embaralhamento da série.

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

Este capítulo apresenta os resultados obtidos com a plataforma desenvolvida e discute suas implicações à luz da literatura e do contexto agrícola mineiro. Os números reportados referem-se às execuções canônicas documentadas em `docs/cp4-clustering/results-v2/` (agrupamento) e `docs/cp5-prediction/results-v4/` (predição), salvo indicação em contrário.

## 5.1 Cobertura e representatividade dos dados

Minas Gerais possui 853 municípios. A cobertura efetiva varia significativamente entre culturas, reflexo da geografia produtiva do estado e não de falha do pipeline.

| Cultura | Municípios utilizados | % do estado | Confiabilidade |
| --- | --- | --- | --- |
| Milho | 850 | 99,6% | Alta — representa MG como um todo |
| Cana-de-açúcar | 832 | 97,5% | Alta |
| Café (total) | 742 | 87,0% | Média |
| Café arábica | 612 | 71,7% | Média |
| Soja | 307 | 36,0% | Média — sub-região sojeira (Triângulo Mineiro e noroeste) |
| Café canephora | 86 | 10,1% | Baixa — cultura marginal em MG |

Esse recorte é consistente com a realidade agrícola: a soja concentra-se em faixa específica do estado; o café canephora (robusta) tem presença residual em MG, sendo dominante no Espírito Santo. Interpretar clusters de soja como perfis de todo Minas Gerais seria metodologicamente incorreto; trata-se de segmentação dentro da região produtora.

No módulo de predição, a cobertura de teste (2020–2024) segue padrão semelhante: milho e cana-de-açúcar lideram em volume de observações; café canephora, com apenas 154 linhas de treino, foi excluído da análise principal por insuficiência amostral.

## 5.2 Resultados do agrupamento

### 5.2.1 Métricas de qualidade

O K-Means selecionou K = 2 para todas as seis culturas — o valor com maior Silhouette Score, sem platô alternativo acima de 95% do máximo. Os scores variaram de 0,48 (café arábica) a 0,75 (cana-de-açúcar):

| Cultura | Silhouette (K-Means) | Silhouette (DBSCAN) | Davies-Bouldin (K-Means) |
| --- | --- | --- | --- |
| Cana-de-açúcar | 0,749 | 0,775 | 0,680 |
| Milho | 0,708 | 0,723 | 0,699 |
| Soja | 0,699 | 0,699 | 0,674 |
| Café canephora | 0,590 | 0,499 | 0,826 |
| Café (total) | 0,581 | 0,701 | 0,731 |
| Café arábica | 0,484 | 0,650 | 0,848 |

Do ponto de vista estatístico, cana-de-açúcar e milho apresentam agrupamentos de alta qualidade (Silhouette > 0,70). O DBSCAN superou o K-Means em Silhouette e Davies-Bouldin em cinco das seis culturas, sugerindo partições ligeiramente mais coesas embora, na prática, ambos os algoritmos convergissem para estrutura predominantemente binária.

### 5.2.2 Interpretação dos perfis

A nomeação automática dos clusters, baseada nos centróides, produziu nomenclatura recorrente em todas as culturas:

| Cluster | Perfil típico |
| --- | --- |
| 0 | Baixa escala / Baixa produtividade |
| 1 | Alta escala / Alta produtividade |

Essa dicotomia confirma parcialmente a hipótese de segmentação em perfis distintos, mas com nuance importante: os grupos refletem sobretudo escala de operação (área plantada, valor da produção, volatilidade absoluta), e não zonas agroecológicas ou padrões de produtividade independentes do tamanho. A análise de componentes principais (PCA) revelou que o primeiro componente explica entre 55% e 59% da variância, direção associada ao eixo volume/escala, indicando que features como `area_media` e `valor_medio`, altamente correlacionadas, comprimem o espaço de agrupamento.

Ainda assim, a distinção entre produtores de menor e maior escala tem relevância prática. Estudos do Censo Agropecuário (IBGE, 2017) documentam forte concentração fundiária e produtiva no agronegócio brasileiro; os clusters capturam essa bimodalidade de forma quantitativa e reprodutível.

### 5.2.3 Discussão crítica do clustering

Os resultados devem ser lidos com cautela em três dimensões:

- Granularidade limitada (k = 2). Perfis intermediários, municípios de média escala com alta produtividade, por exemplo, não emergem. Explorar k = 3 ou k = 4 manualmente reduziria o Silhouette, mas poderia enriquecer a interpretação agronômica.
- Redundância de features. `volatilidade` e `cv` codificam informação sobreposta; `area_media` e `valor_medio` são estruturalmente correlacionadas. Refinar o conjunto de features é caminho natural para uma próxima iteração.
- Cobertura desigual. Resultados de soja e café canephora não generalizam para todo o estado e devem ser apresentados com esse escopo explícito.

Apesar das limitações interpretativas, o pipeline técnico mostrou-se sólido: padronização, seleção automática de hiperparâmetros, diagnósticos de PCA e flags de alerta (`coverage_warning`, `multicollinearity_warning`) conferem transparência aos resultados, qualidade desejável em trabalho acadêmico.

## 5.3 Resultados da predição

### 5.3.1 Evolução metodológica

O módulo preditivo passou por quatro versões iterativas. As versões iniciais (v1 e v2) reportavam R² pooled elevados (0,87–0,98), mas R² within negativo em todas as culturas, sinal de que os modelos capturavam diferenças de escala entre municípios, e não dinâmica temporal dentro de cada município. A introdução de features exógenas PAM na v3/v4, especialmente defasagens de área plantada e colhida, corrigiu parcialmente esse viés.

### 5.3.2 Métricas finais (v4)

| Cultura | Melhor modelo | RMSE | R² pooled | R² within |
| --- | --- | --- | --- | --- |
| Milho | XGBoost | 9.601 | 0,881 | −0,073 |
| Cana-de-açúcar | Persistência | 75.173 | 0,978 | +0,106 |
| Soja | Persistência | 12.728 | 0,961 | +0,218 |
| Café (total) | Ridge | 2.279 | 0,866 | −0,324 |

A métrica R² within é a mais adequada para avaliar capacidade preditiva temporal: valores positivos em cana-de-açúcar (+0,11) e soja (+0,22) indicam que o modelo, neste caso a persistência interanual, consegue antecipar variações ano a ano dentro de cada município. Esse achado é consistente com a literatura sobre séries agrícolas, marcadas por forte autocorrelação temporal.

Para o milho, o XGBoost superou os demais modelos em RMSE, embora o R² within permaneça negativo. As features de defasagem (`lag_2`, `rolling_mean_3`) concentraram a maior importância no XGBoost, confirmando a relevância da história recente de produção.

### 5.3.3 O papel da persistência como baseline

Um resultado que merece destaque, e que não representa falha do pipeline, é a competitividade do modelo de persistência (ŷ = y(t−1)). Em cana-de-açúcar e soja, ele foi selecionado como melhor modelo. Isso significa que, para horizontes de um ano, a produção do ano anterior é o melhor preditor da produção atual, superando regressões mais complexas.

Esse comportamento é esperado em séries agrícolas com baixa volatilidade interanual e tendências graduais. Reconhecer a força de baselines simples é, em si, contribuição metodológica: evita que métricas infladas por escala cross-sectional mascarem a ausência de sinal preditivo temporal.

### 5.3.4 Limitações preditivas

- Café (total): R² within negativo (−0,32) sugere que os modelos testados não capturam bem a dinâmica intra-municipal do setor cafeeiro, possivelmente afetado por ciclos bienais e fatores não observados no PAM.
- Café canephora: amostra insuficiente (154 linhas de treino) — excluída da análise principal.
- Avaliação single-step: previsões encadeadas multi-step degradam o desempenho (soja +22%, cana +41% de RMSE), indicando que o sistema é mais confiável para horizonte de um ano.
- Features agregadas de CP3 foram intencionalmente excluídas da predição para evitar vazamento temporal.

## 5.4 Resultados do sistema RAG

O pipeline RAG gera documentos analíticos para cada par (município, cultura) com produção positiva em MG, indexados em pgvector para consulta semântica. A arquitetura permite que perguntas em linguagem natural, como "Qual a tendência da soja em Uberlândia?" ou "Em qual cluster está Patrocínio para café arábica?", sejam respondidas com base em dados reais do pipeline, e não em conhecimento genérico do modelo de linguagem.

Os critérios de sucesso definidos para o módulo incluem:

| Pergunta de referência | Critério |
| --- | --- |
| Tendência da soja em Uberlândia | Mencionar CAGR e município; citar fonte |
| Cluster de Patrocínio (café arábica) | Nome do cluster correto |
| Previsão de milho para 2024 | Valor coerente ou indicação de dado indisponível |
| Comparação de estabilidade entre municípios | Usar classificação de CV do contexto |

A integração com os resultados de CP3 (features), CP4 (clusters) e CP5 (predições) garante que as respostas refletem o estado atual dos pipelines analíticos. Cada resposta inclui citação das fontes recuperadas, atendendo ao requisito de rastreabilidade.

As limitações do RAG incluem: escopo restrito a MG; um documento por par município–cultura (sem fragmentação fina de séries temporais); dependência de API externa para embeddings e geração; e qualidade condicionada à execução prévia dos pipelines de ML.

## 5.5 A plataforma integrada

A interface Streamlit consolida os resultados dos módulos anteriores em experiência unificada. O mapa interativo de Minas Gerais permite visualizar a distribuição espacial dos clusters por cultura; a tela de análise municipal exibe séries históricas sobrepostas às previsões; e o chat RAG democratiza o acesso aos insights para usuários sem conhecimento em SQL ou Python.

Do ponto de vista do objetivo geral do TCC, a plataforma cumpre o propósito de integrar análise descritiva, agrupamento, predição e consulta semântica em um único sistema, ainda que o checkpoint de integração ponta a ponta (CP9) permaneça em finalização.

## 5.6 Síntese da discussão

Os resultados confirmam parcialmente a hipótese central: é possível segmentar municípios mineiros em perfis produtivos distintos e gerar previsões e consultas analíticas a partir de séries históricas da PAM. Contudo, a pesquisa revelou nuances que enriquecem a discussão acadêmica:

- Agrupamento captura escala, não apenas perfil agronômico: a estrutura binária (pequeno vs grande produtor) é estatisticamente robusta, mas agronomicamente simplificada.
- Métricas de predição exigem leitura cuidadosa: R² pooled alto pode mascarar ausência de sinal temporal; R² within é indicador mais honesto para séries municipais.
- Baselines simples são competitivos: a persistência interanual não deve ser descartada como "modelo trivial"; é, frequentemente, o melhor preditor disponível.
- Cobertura varia por cultura: generalizações estaduais são válidas para milho e cana-de-açúcar; devem ser contextualizadas para soja e café.
- RAG viabiliza consulta semântica sobre dados estruturados: a combinação de embeddings, banco vetorial e LLM amplia o alcance da plataforma para além de dashboards estáticos.

# 6 Conclusão

Este trabalho apresentou o desenvolvimento da plataforma Aquele Trem, sistema inteligente voltado à análise, agrupamento, predição e consulta semântica da produção agrícola municipal de Minas Gerais, com base exclusiva nos dados da Pesquisa Agrícola Municipal (PAM) do IBGE para o período de 2000 a 2024.

## 6.1 Síntese do que foi realizado

O objetivo geral — desenvolver uma plataforma integrada capaz de processar séries históricas agrícolas para fornecer análises descritivas, agrupamentos inteligentes e previsões relacionadas à dinâmica produtiva dos municípios mineiros — foi atendido na estrutura principal do sistema. Concretamente:

- Foi implementado um pipeline de engenharia de dados que extrai, normaliza e valida 249.300 registros da tabela SIDRA 5457, com tratamento rigoroso de sentinelas e relatório de qualidade.
- Foi construída uma camada de persistência em PostgreSQL com pgvector, modelando municípios, culturas, produção, features, clusters, predições e documentos RAG.
- Foi desenvolvida engenharia de features com seis indicadores por município e cultura, incluindo CAGR robusto por regressão log-linear.
- Foram aplicados algoritmos de agrupamento (K-Means e DBSCAN) para seis culturas, com métricas de validação e visualizações interativas; cana-de-açúcar e milho apresentaram Silhouette superior a 0,70.
- Foram treinados e comparados cinco modelos preditivos com validação temporal estrita, identificando sinal preditivo real (R² within positivo) em cana-de-açúcar e soja.
- Foi implementado um sistema RAG com LlamaIndex e pgvector, capaz de responder perguntas analíticas em português com citação de fontes.
- Foi entregue uma interface web em Streamlit com mapa, séries temporais, tabelas de clusters e chat integrado.

## 6.2 Contribuições

Do ponto de vista científico, as principais contribuições deste trabalho são:

- Pipeline reprodutível para transformação de dados PAM/IBGE em indicadores analíticos, agrupamentos e previsões municipais documentados em código, testes e ADRs.
- Evidência empírica de que métricas pooled podem superestimar desempenho preditivo em painéis municipais, e que R² within é indicador mais adequado para avaliar modelos em séries agrícolas.
- Abordagem integrada que combina aprendizado de máquina clássico (clustering, regressão, XGBoost) com RAG para consulta semântica, democratizando o acesso a insights antes restritos a analistas com ferramentas técnicas.
- Transparência metodológica por meio de versionamento de experimentos, flags de diagnóstico e análises críticas arquivadas, adequadas para defesa acadêmica.

## 6.3 Limitações

O estudo reconhece limitações que delimitam o escopo das conclusões:

- Fonte única de dados: apenas PAM/IBGE; variáveis climáticas, de mercado e de solo não foram incorporadas.
- Agrupamento com k = 2: perfis intermediários não emergem; clusters refletem escala mais que zona agroecológica.
- Cobertura desigual entre culturas: soja e café canephora não representam todo o estado.
- Predição de horizonte curto: modelos são mais confiáveis para previsão de um ano; degradação em cenários multi-step.
- Dependência de APIs externas para embeddings e geração de texto no módulo RAG.
- Integração ponta a ponta (CP9) ainda em finalização no momento da redação.

## 6.4 Trabalhos futuros

Como continuidade natural desta pesquisa, sugere-se:

- Refinar o conjunto de features de clustering, removendo redundâncias e explorando k > 2 com validação agronômica.
- Incorporar variáveis exógenas adicionais do próprio PAM (rendimento, valor) em modelos preditivos para café e milho.
- Avaliar modelos específicos para séries temporais (ARIMA, Prophet) como comparativo aos regressores implementados.
- Implementar chunking temporal nos documentos RAG para consultas mais granulares sobre períodos específicos.
- Evoluir a interface para arquitetura desacoplada (API + frontend) conforme planejamento original, mantendo o núcleo analítico.
- Estender a análise para outros estados do Sudeste já presentes na base processada.

## 6.5 Considerações finais

A agricultura mineira gera um volume crescente de dados que, por si só, não se transformam em conhecimento acionável. A plataforma Aquele Trem demonstra que é possível, com técnicas acessíveis de ciência de dados e inteligência artificial, construir um sistema que organiza, segmenta, prevê e torna consultável a produção agrícola municipal de Minas Gerais.

Os resultados não apontam para modelos perfeitos; apontam para um caminho honesto de análise, no qual limitações são documentadas, baselines são respeitadas e métricas são escolhidas conforme a pergunta de pesquisa. Essa postura, mais do que qualquer número isolado, representa a contribuição que este trabalho aspira oferecer ao campo da inteligência artificial aplicada ao agronegócio regional.

# 7 Referências

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. ABNT NBR 14724: informação e documentação: trabalhos acadêmicos: apresentação. 3. ed. Rio de Janeiro: ABNT, 2011.

GÉRON, Aurélien. Mãos à obra: aprendizado de máquina com Scikit-Learn, Keras & TensorFlow: conceitos, ferramentas e técnicas para a construção de sistemas inteligentes. 2. ed. Rio de Janeiro: Alta Books, 2021. (Sugestão de fonte externa confiável e recente para fundamentar ML).

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA (IBGE). PAM - Produção Agrícola Municipal. Rio de Janeiro: IBGE, 2024. Disponível em: https://www.ibge.gov.br. Acesso em: 10 jun. 2026.

LEWIS, Patrick et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. arXiv, 2020. Disponível em: https://arxiv.org/abs/2005.11401. Acesso em: 10 jun. 2026. (Fonte seminal e recente para o conceito de RAG).

NUNES, Fernanda Faustino Nogueira; FARIA, Fernanda Imaculada; LIMA, Gyzely Suely (org.). Guia para normalização de trabalhos acadêmicos do IFTM. Uberaba: IFTM, 2024.
