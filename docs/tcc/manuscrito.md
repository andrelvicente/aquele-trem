# Aquele Trem

Fonte de trabalho a partir da transcrição de `Trabalho_andre.silva - Google Docs.pdf` (1º de novembro de 2026). Conteúdo revisado para as execuções vigentes: agrupamento `docs/cp4-clustering/results-v5/report.json` e predição `docs/cp5-prediction/results-v6/report.json` (ADR 011, teste 2020–2025).

O teste de sensibilidade do agrupamento está em `docs/cp4-clustering/results-v6/` (ADR 013). A partição principal continua sendo a v5.

Formato de trabalho, sem modelo visual do IFTM. Os comentários do orientador foram incorporados: catálogo de perguntas e referências no corpo. O parecer de revisão está no final deste arquivo e fica fora do corpo que vai para a exportação.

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

---

# Parecer de revisão

Material de trabalho sobre o manuscrito acima. Não entra no corpo do TCC. Avalia somente o que este arquivo afirma. Afirmação que depende de `report.json`, ADR ou código ausente do texto fica marcada como não verificável neste arquivo.

O manuscrito entrega a plataforma Aquele Trem como leitura da Produção Agrícola Municipal (PAM, tabela SIDRA 5457, anos 2000–2025, seis culturas). O painel do Sudeste tem 1.662 municípios e 259.272 linhas (Resumo e seção 1). O teste que o capítulo 5 mede é o protocolo de avaliação, mais estreito do que a hipótese de partida da seção 1. Na partição principal (`results-v5`) o K-Means fica em K = 2 e separa escala. No teste 2020–2025 (`results-v6` da predição) o modelo de menor RMSE de validação em 2018–2019 não supera a persistência, ŷ(t) = y(t−1), em erro absoluto médio (MAE, em toneladas). O R² pooled alto descreve diferença de tamanho entre municípios. O acordo 1,00 do chat é acordo com rótulos escritos no projeto. A contribuição que o Resumo, o Abstract e a seção 6 sustentam com essa evidência é o protocolo: R² pooled alto não é sinal de safra, e o número citado no chat é o valor da tabela.

## Diagramas

Figura A — Arquitetura em camadas (seções 3–4.1 e 4.8)

```mermaid
flowchart TD
  csv["CSV wide SIDRA 5457"] --> etl["ETL"]
  etl --> store["Parquet e PostgreSQL"]
  store --> feat["features"]
  feat --> ml["agrupamento e predição"]
  ml --> consulta["consulta"]
  consulta --> tela["Streamlit"]
```

O encadeamento das seções 3 e 6 chega à consulta e ao Streamlit, e a seção 4.1 confirma que a execução entregue usa Streamlit. A mesma seção 4.1 insere, antes da interface, a camada “documentos semânticos para o sistema RAG”, desenhada na Figura F. As quatro telas da seção 4.8 (Dashboard, Análise Municipal, Clusters e Chat RAG) consomem `clusters`, `predicoes` e `documentos_rag`. O resultado do capítulo 5 usa a partição que está em `clusters` e o número que sai da ferramenta SQL. A arquitetura em camadas sustenta esse resultado até a bifurcação da consulta.

Figura B — ETL da SIDRA 5457 (seções 3 e 4.2)

```mermaid
flowchart TD
  bloco["blocos Variável - no CSV wide"] --> longo["painel longo"]
  longo --> traco["- convertido para 0.0"]
  longo --> conf[".. convertido para None, confidencial"]
  longo --> na["... convertido para NaN, não aplicável"]
  traco --> filtro["filtro regional: Sudeste"]
  conf --> filtro
  na --> filtro
  filtro --> parquet["Parquet: 259.272 linhas"]
  cap3["seção 3: dois ou três pontos viram nulo"] --> div["divergência entre seções"]
  conf --> div
  na --> div
```

A tabela da seção 4.2.2 é a regra operacional das sentinelas, e o comando `python -m etl.pipeline` é o que a seção 4.2.3 manda executar. A seção 3 comprime `..` e `...` num único “nulo” e apaga a distinção entre confidencial e não aplicável. A contagem 259.272 linhas concorda com o produto da seção 1, 1.662 × 6 × 26. A seção 4.2.1 descreve a linha como combinação município–ano–cultura–variável e, no mesmo trecho, extrai cinco variáveis numéricas. O manuscrito não imprime um produto que inclua o fator 5. O painel que alimenta o capítulo 5 tem o tamanho 259.272. A chave da linha fica com duas formulações.

Figura C — Features do par município–cultura (seções 4.4 e 5.2.4)

```mermaid
flowchart TD
  serie["série histórica 2000–2024"] --> pm["produtividade_media"]
  serie --> cagr["cagr: exp de beta menos 1, OLS log-linear"]
  serie --> vol["volatilidade em toneladas"]
  serie --> cv["cv: sigma / mu"]
  serie --> area["area_media"]
  serie --> valor["valor_medio"]
  pm --> v5["partição principal v5: seis colunas"]
  cagr --> v5
  vol --> v5
  cv --> v5
  area --> v5
  valor --> v5
  pm --> v6["teste v6"]
  cagr --> v6
  cv --> v6
  vol --> ret["v6 retira área, valor e volatilidade"]
  area --> ret
  valor --> ret
```

As seis fórmulas estão na seção 4.4. A seção 5.2.4 retira área, valor e volatilidade em toneladas e reagrupa com produtividade média, CAGR e CV. Esse recorte é o que faz a v6 deixar de nomear “escala” e o que mantém a v5 como partição principal. A janela da feature termina em 2024 (seção 4.4). O painel, o teste de predição e o chat vão até 2025. O fluxo das colunas concorda com o teste de sensibilidade. O ano final da série usada no agrupamento fica diferente do ano final do restante do trabalho.

Figura D — Agrupamento por cultura (seções 2.2, 4.5, 5.1, 5.2 e 5.2.4)

```mermaid
flowchart TD
  matriz["matriz por cultura, municípios de Minas Gerais"] --> scaler["StandardScaler"]
  scaler --> km["K-Means: K de 2 a 10 pelo maior Silhouette"]
  scaler --> db["DBSCAN: grade de eps e min_samples"]
  db --> ruido["descarte se ruído acima de 15%"]
  km --> met["Silhouette, Davies-Bouldin, Calinski-Harabasz, PC1"]
  ruido --> met
  met --> clusters["tabela clusters"]
  clusters --> tela["tela permanece na v5"]
  v6in["v6: produtividade média, CAGR e CV"] --> v6k["K pelo maior Silhouette entre 2 e 10"]
  v6k --> v6out["não grava em clusters"]
```

A silhueta que escolhe o K é a mesma que o capítulo 5 reporta. A seção 2.2 e a abertura do capítulo 5 chamam essa silhueta de in-sample. O cotovelo entra no relatório “para auditoria” (seção 4.5) e não escolhe o K. A tabela da seção 5.1 é a evidência da partição que a tela usa:

| Cultura | Usados | Descartados | K | Silhouette K-Means | Davies-Bouldin | PC1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | 310 | 543 | 2 | 0,724 | 0,620 | 0,591 |
| Milho | 850 | 3 | 2 | 0,708 | 0,689 | 0,587 |
| Café total | 742 | 111 | 2 | 0,568 | 0,750 | 0,568 |
| Café arábica | 612 | 241 | 2 | 0,490 | 0,834 | 0,567 |
| Café canephora | 88 | 765 | 2 | 0,811 | 0,123 | 0,559 |
| Cana-de-açúcar | 832 | 21 | 2 | 0,767 | 0,620 | 0,559 |

Usados mais descartados somam 853 em cada linha, como a seção 5.1 afirma. A soma da coluna Usados é 3.434 pares município–cultura. O fluxo da v5 até `clusters` e até a tela concorda com a seção 5.2.4. O fluxo da v6 termina fora de `clusters`. A seção 4.5, lida sozinha, só descreve a gravação em `clusters` e em `data/processed/clustering/report.json`.

Figura E — Protocolo temporal da predição (seções 2.3, 4.6 e 5.3)

```mermaid
flowchart TD
  alvo["alvo: quantidade_produzida"] --> treino["treino com ano ≤ 2019"]
  treino --> rl["Regressão Linear: baseline interpretável"]
  treino --> ridge["Ridge: baseline regularizado"]
  treino --> xgb["XGBoost: não linear, tuning de max_depth e n_estimators"]
  treino --> pers["Persistência: ŷ = y de t−1"]
  treino --> lw["linear_within: efeito fixo municipal"]
  rl --> sel["modelo reportado: menor RMSE de validação em 2018–2019"]
  ridge --> sel
  xgb --> sel
  pers --> sel
  lw --> sel
  sel --> teste["teste 2020–2025"]
  teste --> comp["comparação com a persistência"]
  alt["v5 da predição: escolha pelo RMSE de teste"] --> nao["não é a reportada"]
```

Os cinco papéis saem da tabela da seção 4.6. A regra de seleção sai das seções 2.3, 3 e 5.3. A seção 4.6 descreve treino com ano ≤ 2019 e teste em 2020–2025, e omite o passo 2018–2019. A tabela da seção 5.3 é a evidência do modelo que essa regra escolheu. MAE e RMSE estão em toneladas (seção 2.3). O cabeçalho da tabela marca “(t)” nas colunas de MAE.

| Cultura | Modelo reportado | MAE do modelo (t) | MAE da persistência (t) | RMSE do modelo | RMSE da persistência | R² pooled | R² within do modelo | R² within da persistência |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | Ridge | 7.016,1 | 4.863,0 | 15.066,4 | 14.024,1 | 0,957 | 0,331 | −0,153 |
| Milho | Persistência | 2.193,7 | 2.193,7 | 10.712,1 | 10.712,1 | 0,854 | −0,683 | −0,683 |
| Café total | Ridge | 906,6 | 868,7 | 2.295,5 | 2.794,7 | 0,858 | −0,521 | −1,498 |
| Café arábica | XGBoost | 938,3 | 918,9 | 2.363,5 | 2.886,3 | 0,856 | −0,123 | −1,500 |
| Café canephora | Persistência | 106,8 | 106,8 | 354,1 | 354,1 | 0,908 | −0,030 | −0,030 |
| Cana-de-açúcar | Regressão linear | 14.263,3 | 12.182,3 | 74.526,7 | 73.472,3 | 0,982 | 0,123 | −0,048 |

O fluxo da regra ADR 011 concorda com essa tabela: Ridge, persistência, Ridge, XGBoost, persistência e regressão linear. A seção 4.6 ainda documenta “70.620 linhas na execução v4” e a pasta `docs/cp5-prediction/`, sem o `results-v6`. O `linear_within` não aparece na coluna “Modelo reportado”.

Figura F — Dois caminhos de consulta (seções 1, 2.4, 4.1, 4.7, 4.8 e 5.4)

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
  narrativa --> div["divergência entre seções"]
  geracao --> div
```

O ramo de cima é o Resumo, as seções 2.4 e 5.4 e a contribuição declarada. O ramo de baixo é a seção 4.7: “O fluxo implementado segue a arquitetura clássica de RAG”, com LlamaIndex, `gpt-4o-mini` ou `gemini-1.5-flash`, e resposta com fontes recuperadas. O manuscrito não descreve um nó em que os dois ramos se encontrem. O acordo 1,00 da seção 5.4 está escrito sobre parser, intenção e SQL do gabarito. Ele mede esse ramo. A quarta tela chama-se “Chat RAG” (seção 4.8).

Figura G — Sequência de execução (seção 4.9)

```mermaid
flowchart TD
  c1["1. docker compose up -d"] --> c2["2. alembic upgrade head"]
  c2 --> c3["3. python -m etl.pipeline"]
  c3 --> c4["4. python -m db.loaders"]
  c4 --> c5["5. python -m ml.features"]
  c5 --> c6["6. python -m ml.clustering"]
  c6 --> c7["7. python -m ml.prediction"]
  c7 --> c8["8. python -m rag.pipeline"]
  c8 --> c9["9. streamlit run app/main.py"]
```

Os nove comandos estão na seção 4.9, na ordem em que outro pesquisador sobe o ambiente. A seção 4.8 descreve as quatro telas e não essa sequência. Os comandos não carregam `run_id`, não separam a partição v5 do teste v6 do agrupamento e não separam a execução v4 da predição do `results-v6` que o capítulo 5 tabula. A sequência reproduz um sistema. Os números da defesa estão nos `report.json` nomeados no capítulo 5.

Figura H — Hipótese de partida e hipótese medida (seções 1, 5.3, 5.4 e 5.5)

```mermaid
flowchart TD
  p1["partida: perfis agrícolas distintos"] --> m1["medida: agrupa por escala"]
  m1 --> r1["não confirmada neste recorte, perfis agroecológicos. K = 2 nas seis"]
  p2["partida: previsão melhor que o ano anterior"] --> m2["medida: emite uma previsão"]
  m2 --> r2["não confirmada neste recorte. Persistência com MAE menor ou igual nas seis"]
  p3["partida: consulta acompanha esse resultado"] --> m3["medida: responde um catálogo fechado"]
  m3 --> r3["veredito ausente na seção 5.5. Acordo 1,00 com o gabarito do autor. Arquivo externo: 0 frases"]
```

A seção 1 enuncia os três braços e já diz que o medido é mais estreito. A seção 5.5 reescreve a hipótese medida como “agrupa por escala, emite uma previsão e responde um catálogo” e aplica “não se confirma neste recorte” a perfis agroecológicos e ao aprendizado que supera o ano anterior. O K = 2 e a tabela de MAE sustentam esses dois vereditos. O terceiro braço muda de objeto: a seção 5.5 não escreve confirmação nem recusa para a consulta. A seção 6 trata o chat como parte do sistema atingido. As doze variáveis da seção 4.6 (defasagens 1–3, médias móveis, ano, variação percentual, defasagens de área plantada, área colhida e rendimento médio, baseline municipal) não incluem o cluster. O MAE compara o modelo reportado com a persistência. Esse desenho mede o erro do modelo. Ele não mede se o perfil reduz o erro.

## Achados

1. **Seções 4.1 e 4.7 contra as seções 2.4 e 5.4.** A seção 4.7 afirma: “O fluxo implementado segue a arquitetura clássica de RAG.” A seção 5.4 afirma: “O caminho do número é parser, ferramenta SQL com parâmetros, número citado. O modelo de linguagem não escreve SQL.” A seção 4.8 nomeia a tela “Chat RAG” e inclui `documentos_rag` entre as tabelas lidas. O manuscrito não junta os dois caminhos. Efeito na defesa: o acordo 1,00 fica atribuível ao parser e ao SQL do gabarito. A figura sem legenda e a palavra-chave de recuperação aumentada por geração descrevem o outro ramo. O número citado, que é a contribuição, é o da seção 5.4.

2. **Seções 4.6 e 4.7.1 contra a tabela da seção 5.3.** A seção 4.6 registra “70.620 linhas na execução v4” e documenta `docs/cp5-prediction/`. A seção 5 abre com `docs/cp5-prediction/results-v6/report.json`, `run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`, gerado em 2026-10-24. A seção 5.3 separa a escolha pelo RMSE de teste, “usada na v5 da predição”, da regra reportada. O mesmo token “v5” é a partição principal do agrupamento e, na predição, a regra que o texto descarta. A seção 4.7.1 grava no documento “a previsão do melhor modelo para o ano de teste”. A única vitória de MAE no teste é café total no XGBoost, 860,3 t contra 868,7 t da persistência, e a seção 5.3 diz que esse modelo não é o reportado. O reportado do café total é o Ridge, MAE 906,6 t. Efeito: “melhor modelo” e “execução v4” podem citar outra linha que a coluna “Modelo reportado”. O manuscrito não diz se 2018–2019 sai do ajuste “ano ≤ 2019” ou permanece dentro dele. Esse ponto depende da ADR 011 e é não verificável neste arquivo.

3. **Seção 1 contra a seção 4.6, lida pela seção 5.5.** A hipótese de partida diz que os perfis “permitem previsões melhores do que repetir o ano anterior”. O módulo de predição não recebe o cluster entre as doze variáveis. A seção 5.5 separa os vereditos, e a evidência sustenta essa separação. Efeito: a frase encadeada da seção 1 pede um teste que o desenho não faz. A conclusão da seção 6, sistema atingido e descoberta de perfil regional e de safra não atingidas, concorda com a tabela de MAE e com o K = 2. Na mesma tabela, milho e café canephora têm o próprio modelo reportado igual à persistência, então o MAE empata (2.193,7 t e 106,8 t). “Perde”, na seção 6, descreve soja, café total, café arábica e cana-de-açúcar. “Não superou”, no Resumo, cobre também o empate.

4. **Seções 4.2.1 e 4.4 contra a seção 1 e a tabela 5.1.** A seção 4.4 fala em “aproximadamente 9.972 linhas” em `features_ml`, produto exato de 1.662 × 6, e em “cerca de 6.858” linhas de Minas Gerais com features completas. A tabela 5.1 fixa 853 municípios, usados mais descartados, em toda cultura. A soma dos usados é 3.434. O teto de pares município–cultura em Minas Gerais, 853 × 6, é 5.118. O 6.858 não cabe nesse teto. Efeito: o tamanho da amostra que entra no K-Means é o da coluna Usados. O 6.858, citado na defesa no lugar da tabela, troca o N do capítulo 5. A chave “município–ano–cultura–variável” (seção 4.2.1) também não fecha com 259.272 = 1.662 × 6 × 26.

5. **Seções 2.2, 4.5 e 5.2.** “Neste trabalho o K é o maior Silhouette entre 2 e 10, na mesma matriz que depois é reportada. Essa silhueta é in-sample.” O desenho escolhe e reporta o mesmo índice. Ele sustenta a comparação interna de K. No café canephora, K = 2, o grupo alto tem 1 município, Santa Rita do Itueto, e a Silhouette é 0,811. A seção 5.2 já diz: “Essa silhueta descreve um ponto isolado.” O Davies-Bouldin dessa linha é 0,123, o menor da tabela, e o texto não estende o aviso ao índice. Com um município no grupo alto, a dispersão desse grupo entra na conta do Davies-Bouldin. Efeito: 0,811 e 0,123 descrevem o ponto isolado. A leitura de partição que o capítulo 5 sustenta é outra: grupo alto pequeno (soja 12 de 310, milho 29 de 850, café total 83 de 742, arábica 76 de 612, cana 23 de 832, canephora 1 de 88) e eixo de escala.

6. **Seção 5.2.4 contra as seções 4.5 e 4.8.** A v6 tira área, valor e volatilidade em toneladas, mantém produtividade média, CAGR e CV, e “não grava em `clusters`”. A tela permanece na v5. O K deixa de ser 2 em soja, café total, arábica e canephora (ficam em 3) e continua 2 em milho e cana. A silhueta cai nas seis. Os valores impressos são soja, de 0,724 para 0,557, e canephora, de 0,811 para 0,367. Os outros quatro valores da v6 não estão na tabela. O terceiro grupo da soja, do café total e da arábica é um município de CAGR extremo: Monte Azul, Carvalhos e São João do Pacuí. A área, lida depois do ajuste, segue maior na mediana do grupo de maior produtividade: 1.995 ha contra 65 ha na soja e 641 ha contra 7 ha no café total. Efeito: a frase “separa escala” apoia-se nesse teste e nos tamanhos dos grupos, e a silhueta in-sample é o critério de escolha do K. A seção 4.5 não nomeia a v5 como o que a tela mostra.

7. **Seção 5.4.** A v3 tem 291 rótulos escritos no projeto. A fidelidade ponta a ponta nas 40 primeiras perguntas de valor pontual deu 1,00. A v4 mede o parser em 297 rótulos, acerto 1,00 de intenção, entidade, variável e período, e acordo da ferramenta com o SQL do gabarito em 134 consultas, também 1,00. O arquivo `docs/cp6-rag/externas/perguntas.txt` tem 0 frases. A v4 não repetiu as 40 perguntas e não apagou a v3. Esse 1,00 mede acordo com o gabarito do autor no catálogo fechado. Esse 1,00 não mede avaliador externo, frase que o autor não escreveu, qualidade de embedding nem o ramo da seção 4.7. Efeito: o número permanece na defesa com esse escopo.

8. **Seção 3 contra a tabela 4.2.2.** A seção 3 afirma: “O traço vira zero. Dois ou três pontos viram nulo.” A tabela 4.2.2 separa `-` → 0,0, `..` → None confidencial e `...` → NaN não aplicável. Efeito: o capítulo de metodologia funde dado confidencial e dado não aplicável. A regra que o pipeline declara está na seção 4.2.2.

9. **Seção 5.1.** Minas Gerais entra com 853 municípios. Soja usa 310 e descarta 543. Café canephora usa 88 e descarta 765. A seção 5.1 afirma que soja e canephora não representam o estado. PC1 fica entre 0,559 e 0,591. “O aviso de multicolinearidade só dispara acima de 0,60, então a soja em 0,591 não acende o aviso.” Efeito: o silêncio do aviso na soja é o limiar 0,60, e o texto já registra isso. O eixo de escala continua compatível com um primeiro componente nessa faixa.

10. **Seções 3 e 5.4.** “O café total já inclui arábica e canephora. Somar os três conta a lavoura duas vezes.” As tabelas 5.1 e 5.3 mantêm as três séries em linhas separadas. “Café” sem variante, no chat, é o total. Efeito sobre a conclusão: nenhum resultado impresso soma as três linhas. O aviso protege a leitura do catálogo.

11. **Seção 5.2, DBSCAN.** O K-Means, no resultado, separa escala. O DBSCAN está definido por densidade e ruído (seções 2.2 e 4.5), com descarte de grade acima de 15% de ruído. O capítulo 5 compara Silhouette e não descreve grupos, ruído retido nem se o DBSCAN também separa escala. Estão impressos soja, K-Means 0,724 contra DBSCAN 0,700, e canephora, 0,811 contra 0,470. “DBSCAN supera o K-Means em Silhouette em quatro culturas: milho, café total, arábica e cana.” Os quatro índices do DBSCAN não estão na tabela: a ordenação é afirmação do parágrafo, e a magnitude é não verificável neste arquivo. “A frase ‘cinco de seis’ não se sustenta nesta execução.” A conclusão não depende do DBSCAN.

12. **Seção 5.3, o que cada métrica mede, com a definição da seção 2.3.** MAE e RMSE medem erro em toneladas. A persistência é ŷ(t) = y(t−1). O R² pooled “pode ser alto só porque os municípios têm tamanhos diferentes”. Na tabela ele vai de 0,854 a 0,982. O R² within, depois de tirar a média do município, “diz se o modelo acompanha o ano”. Ele é positivo para o modelo reportado na soja (0,331) e na cana (0,123), e negativo no café total (−0,521) e na arábica (−0,123), ainda acima do R² within da persistência nessas quatro culturas. Milho e canephora empatam porque o modelo reportado é a persistência. Os percentuais de RMSE da seção 5.3 fecham com as células: café total 17,9%, arábica 18,1%, soja pior 7,4%, cana pior 1,4%. Efeito: a conclusão pelo MAE permanece. Soja e cana são as únicas linhas com R² within positivo, ao lado de MAE pior. “Sinal preditivo real” não descreve esse teste, e a seção 5.3 já o diz. Arábica e canephora “só têm feature completa em 2017–2019”. O Resumo menciona o treino útil da arábica e omite o canephora.

13. **Reprodutibilidade, seções 3, 4.5, 4.6, 4.9 e 5.** Com a seção 4.9, as ADRs citadas e os JSON nomeados, outro pesquisador reencontra os números se abrir os arquivos do capítulo 5. Se reexecutar os nove comandos, o texto deixa ambíguo: agrupamento v5 `run_id` `bb80da1c-965e-4fa3-a3d3-7d16d298a1c9` contra exportação `data/processed/clustering/report.json`; agrupamento v6 `run_id` `bd276416-cf18-4d68-b931-dd01bcbf9a4a`, que não grava em `clusters`; predição reportada `results-v6` contra “execução v4” com 70.620 linhas; predição v5, escolha pelo RMSE de teste, não reportada. Hiperparâmetros da grade DBSCAN e de `max_depth` e `n_estimators` não estão no arquivo: não verificável neste arquivo. `RANDOM_STATE = 42` está na seção 4.9. A seção 3 diz que o pgvector “guarda o glossário”. As seções 4.3 e 4.7 descrevem textos analíticos e embeddings em `documentos_rag`. “CP0 a CP8” (abertura do capítulo 4) não lista a entrega de cada checkpoint: não verificável neste arquivo. Calinski-Harabasz é calculado na seção 4.5 e não tem valor no capítulo 5.

14. **Linguagem.** “Cinco de seis”, “sinal preditivo real” e “perfis agroecológicos” aparecem no capítulo 5 como formulações que esta execução não sustenta, e o Resumo e a seção 6 não as recolocam como resultado. Permanecem, no desenvolvimento, “perfis produtivos semelhantes” (seção 4.5), “arquitetura clássica de RAG” (seção 4.7) e “A reprodutibilidade é garantida” (seção 4.9). A última frase cobre o esqueleto dos comandos e o `RANDOM_STATE`. Ela não cobre o `run_id` que a tabela usa.

15. **Forma.** A folha de aprovação está com “XX de xxxxxxxxxx de 2026” e dois convites “Prof. Dr. Nome Completo, IFTM” (nota de abertura do arquivo). A Figura 1 (seção 4.1) e a figura “Fluxo de consulta RAG” (seção 4.7) têm título e, no arquivo, não têm legenda do desenho. Resumo e Abstract sustentam o mesmo resultado numérico: K = 2, escala, MAE, RMSE de café total e arábica, catálogo, SQL, protocolo. O Abstract não nomeia DBSCAN, que o Resumo põe no objetivo, e não lista os tipos de pergunta. As palavras-chave fecham com “recuperação aumentada por geração” / “retrieval-augmented generation”, rótulo que a seção 4.7 adota e que as seções 1, 2.4 e 5.4 substituem pelo número vindo da ferramenta SQL. As colunas de RMSE na tabela 5.3 não repetem a unidade. A seção 2.3 define RMSE em toneladas.

## O que está bem sustentado e deve permanecer na defesa

O protocolo é o objeto comum do Resumo, do Abstract, das seções 2.3, 5.3 e 6. R² pooled de 0,854 a 0,982, com R² within muito menor e MAE que não melhora, sustenta a frase “R² pooled alto não é sinal de safra”.

K = 2 nas seis culturas, nomes de baixa e alta escala, grupo alto pequeno, Sul de Minas e Zona da Mata sem grupo próprio, e a v6 sem área, valor e volatilidade: esse conjunto sustenta “separa escala” na partição que entra na tela e em `clusters`. A v6 fica como teste de sensibilidade. A silhueta in-sample e o ponto isolado do canephora já estão qualificados na seção 5.2 e devem continuar qualificados.

A regra “menor RMSE em 2018–2019”, distinta do RMSE de teste, sustenta a coluna “Modelo reportado”. Café total e arábica podem permanecer como melhora de RMSE (17,9% e 18,1%) com MAE ainda pior, e o XGBoost de 860,3 t permanece fora do modelo reportado. A persistência como ŷ(t) = y(t−1) está estável da seção 2.3 à tabela.

O chat permanece como catálogo fechado para município de Minas Gerais, seis culturas, cinco variáveis e anos 2000–2025, com recusa de clima, preço e ano fora da série, e com “café” sem variante igual ao total. O 1,00 permanece como acordo com o gabarito do autor, com o arquivo externo em 0 frases.

A fonte única SIDRA 5457, o aviso de não somar café total com arábica e canephora, a cobertura de 853 municípios e o limiar de PC1 em 0,60 já estão escritos no tamanho da evidência. A seção 6 deixa clima e preço fora do recorte. Essa fronteira deve permanecer.

## Três revisões prioritárias

1. **Seções 4.1, 4.7 e palavras-chave.** Pronto quando a figura de fluxo e a frase “O fluxo implementado segue a arquitetura clássica de RAG” descreverem o mesmo caminho da frase da seção 5.4, “O caminho do número é parser, ferramenta SQL com parâmetros, número citado”, incluindo a recusa e a omissão do número que não está na ferramenta. A legenda passa a nomear esses passos. A palavra-chave de recuperação aumentada por geração fica no mesmo sentido da seção 1, o contraste com Lewis et al. (2020), ou sai se o fluxo implementado for o da seção 5.4.

2. **Seção 4.6 e a expressão “melhor modelo” na seção 4.7.1.** Pronto quando a seção 4.6 nomear `docs/cp5-prediction/results-v6/report.json` e o `run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`, escrever a seleção pelo menor RMSE de validação em 2018–2019 e dizer se esses anos entram no ajuste do treino com ano ≤ 2019. A “execução v4” com 70.620 linhas deixa de poder ser lida como a tabela 5.3. “Melhor modelo” passa a ser a coluna “Modelo reportado” dessa tabela, ou o texto declara que o documento guarda outro modelo. O XGBoost do café total, MAE 860,3 t, continua fora dessa coluna.

3. **Seções 4.2.1, 4.4 e 3.** Pronto quando a chave da linha do Parquet concordar com 259.272 = 1.662 × 6 × 26, da seção 1, e quando o “6.858” da seção 4.4 concordar com a coluna Usados da tabela 5.1 (soma 3.434; usados mais descartados = 853 em cada cultura). A frase de sentinelas da seção 3 passa a distinguir as três linhas da tabela 4.2.2: `-` → 0, `..` → nulo confidencial, `...` → não aplicável.
