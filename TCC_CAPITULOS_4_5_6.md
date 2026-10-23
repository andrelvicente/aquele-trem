# Capítulos 4, 5 e 6 — Trabalho de Conclusão de Curso

**Título:** Aquele Trem: Plataforma Inteligente para Análise, Agrupamento e Predição da Produção Agrícola Municipal de Minas Gerais utilizando técnicas de Inteligência Artificial  
**Autor:** André Luiz Vicente Silva  
**Orientador:** Prof. Dr. Carlos Magno Queiroz  

> Este documento contém os capítulos ainda não redigidos no manuscrito original. O texto foi elaborado a partir da implementação efetiva do repositório do projeto e dos experimentos documentados em `docs/`. Os comentários do orientador nas seções anteriores serão tratados em etapa posterior.

---

## 4 DESENVOLVIMENTO

Este capítulo descreve como a plataforma **Aquele Trem** foi construída na prática. Enquanto a Metodologia (Capítulo 3) apresenta o desenho geral da pesquisa, aqui detalham-se as decisões de implementação, os módulos desenvolvidos e o encadeamento entre eles — de modo que outro pesquisador possa compreender o caminho percorrido e, com os mesmos dados e instruções de execução, reproduzir o sistema.

O desenvolvimento foi organizado em checkpoints sequenciais (CP0 a CP8), cada um fechando uma entrega verificável antes de avançar para a etapa seguinte. Essa abordagem incremental permitiu validar hipóteses parcialmente — por exemplo, a qualidade dos agrupamentos antes de alimentar o módulo de consulta em linguagem natural — e reduzir o risco de acumular erros estruturais ao longo do pipeline.

### 4.1 Visão geral da arquitetura

A arquitetura adotada segue um fluxo em camadas: os dados brutos da PAM/IBGE passam por extração e normalização; são persistidos em banco relacional; alimentam pipelines de engenharia de features, agrupamento e predição; e, por fim, são convertidos em documentos semânticos para o sistema RAG e expostos na interface web.

```mermaid
flowchart TD
    A["IBGE SIDRA 5457\nibge_pam_raw_dataset.csv"] --> B["ETL\n(etl/)"]
    B --> C[("PostgreSQL\n+ pgvector")]
    C --> D["Features ML\n(ml/features/)"]
    D --> C
    C --> E["Clustering\n(ml/clustering/)"]
    C --> F["Predição\n(ml/prediction/)"]
    E --> C
    F --> C
    C --> G["RAG\n(rag/)"]
    G --> H["Interface Streamlit\n(app/)"]
    E --> H
    F --> H
```

A única fonte de dados do sistema é a tabela SIDRA 5457 do IBGE, exportada em formato wide (`data/ibge_pam_raw_dataset.csv`), que unifica lavouras temporárias e permanentes para o período de 2000 a 2025. O recorte analítico principal concentra-se em Minas Gerais, embora o ETL também processe os demais estados do Sudeste (SP, RJ e ES) para manter consistência regional na base.

A stack tecnológica consolidada no repositório é:

| Camada | Tecnologias |
|--------|-------------|
| Linguagem | Python 3.12 |
| Processamento | Pandas, Polars |
| Persistência | PostgreSQL 16 + extensão pgvector |
| Modelagem | Scikit-learn, XGBoost |
| RAG | LlamaIndex, embeddings OpenAI |
| Backend de dados | SQLAlchemy, Alembic, Pydantic |
| Interface | Streamlit, Plotly, Folium |

Durante o planejamento inicial, cogitou-se uma interface em React com API FastAPI. Na execução do TCC, optou-se pelo Streamlit por permitir integrar visualizações, mapas e chat em um único aplicativo Python, acelerando a entrega da plataforma integrada sem sacrificar a conexão direta com os pipelines de ciência de dados. O núcleo analítico — ETL, banco, ML e RAG — permanece independente da camada de apresentação.

### 4.2 Engenharia de dados (ETL)

O pipeline de extração, transformação e carga (ETL) constitui o alicerce de todo o sistema. Sem dados padronizados e auditáveis, os modelos de agrupamento e predição perderiam consistência e rastreabilidade.

#### 4.2.1 Extração da tabela SIDRA 5457

O arquivo bruto do IBGE apresenta estrutura wide: cada bloco de colunas corresponde a uma variável agrícola (área plantada, área colhida, quantidade produzida, rendimento médio e valor da produção), identificada pelo marcador `Variável -` no cabeçalho. O extrator (`etl/extractors/sidra_5457.py`) detecta essas seções automaticamente e converte o dataset para formato longo, com uma linha por combinação município–ano–cultura–variável.

As seis culturas consideradas são: soja, milho, cana-de-açúcar, café (total), café arábica e café canephora. As cinco variáveis numéricas extraídas alimentam todas as etapas posteriores.

#### 4.2.2 Tratamento de qualidade

O IBGE utiliza sentinelas para indicar ausência ou confidencialidade de dados. O módulo de transformação (`etl/transformers/sentinels.py`) aplica as seguintes regras:

| Sentinela no CSV | Tratamento |
|------------------|------------|
| `-` | Convertido para `0.0` (ausência de produção) |
| `..` | Convertido para `None` (dado confidencial) |
| `...` | Convertido para `NaN` (não aplicável) |

Após a limpeza, aplica-se filtro regional para os quatro estados do Sudeste (`etl/transformers/region_filter.py`). O resultado é exportado em Parquet (`data/processed/pam_sudeste.parquet`), totalizando 259.272 linhas, acompanhado de relatório de qualidade em JSON.

#### 4.2.3 Execução

```bash
python -m etl.pipeline
```

O pipeline é determinístico e coberto por 13 testes automatizados em `tests/etl/`, garantindo que alterações futuras não quebrem o contrato de dados esperado pelos módulos subsequentes.

### 4.3 Camada de persistência

Os dados normalizados são carregados em PostgreSQL com a extensão pgvector, que armazena embeddings semânticos para o RAG. O esquema relacional (`db/models/`) contempla as seguintes entidades principais:

| Tabela | Finalidade |
|--------|------------|
| `municipios` | Cadastro IBGE dos municípios (1.662 no Sudeste) |
| `culturas` | Catálogo das seis culturas analisadas |
| `producao_agricola` | Série temporal municipal (259.272 registros) |
| `features_ml` | Indicadores agregados por município e cultura |
| `clusters` | Resultados de agrupamento (K-Means e DBSCAN) |
| `predicoes` | Previsões por modelo, município, cultura e ano |
| `documentos_rag` | Textos analíticos e vetores para busca semântica |

As migrações são versionadas com Alembic; a carga é idempotente (`python -m db.loaders`), permitindo reexecutar o processo sem duplicar registros. O índice HNSW em `documentos_rag.embedding` acelera a busca por similaridade vetorial no fluxo RAG.

A infraestrutura local é provisionada via Docker Compose (`docker compose up -d`), com variáveis de ambiente centralizadas em `.env`, seguindo o princípio twelve-factor de configuração externa ao código.

### 4.4 Engenharia de features

Antes do agrupamento, cada par município–cultura recebe um perfil numérico consolidado a partir da série histórica 2000–2025 (`ml/features/compute.py`). As features calculadas são:

| Feature | Descrição | Fórmula |
|---------|-----------|---------|
| `produtividade_media` | Rendimento médio histórico | Média de `rendimento_medio` |
| `cagr` | Taxa composta de crescimento | `exp(β) − 1`, com β da regressão OLS log-linear sobre anos com produção positiva |
| `volatilidade` | Oscilação da produção | Desvio-padrão amostral de `quantidade_produzida` |
| `cv` | Estabilidade relativa | `σ / μ` da produção (coeficiente de variação) |
| `area_media` | Escala de plantio | Média de `area_plantada` |
| `valor_medio` | Valor econômico médio | Média de `valor_producao` |

A escolha do CAGR por regressão log-linear (em vez de comparação pontual entre primeiro e último ano) foi documentada na ADR 001, por ser mais robusta a anos atípicos na série. O resultado são aproximadamente 9.972 linhas em `features_ml`, das quais 6.868 referem-se a municípios de Minas Gerais com features completas para clustering (execução v3).

### 4.5 Módulo de agrupamento (clustering)

O agrupamento segmenta municípios mineiros em perfis produtivos semelhantes, cultura a cultura. O pipeline (`python -m ml.clustering`) executa dois algoritmos em paralelo para cada uma das seis culturas:

**K-Means** — algoritmo principal. As features são padronizadas (`StandardScaler`); o número de clusters *k* é selecionado entre 2 e 10 pelo maior Silhouette Score. A curva de inércia (método do cotovelo) é registrada no relatório para auditoria.

**DBSCAN** — abordagem complementar baseada em densidade. Realiza-se busca em grade sobre os hiperparâmetros `eps` e `min_samples`, descartando configurações com mais de 15% de pontos classificados como ruído.

As métricas de validação incluem Silhouette Score, índice Davies-Bouldin e Calinski-Harabasz. Diagnósticos adicionais registram variância explicada pelo PCA, alertas de multicolinearidade (PC1 > 60%) e cobertura municipal. Os resultados são persistidos na tabela `clusters` e exportados em `data/processed/clustering/report.json`, com visualizações interativas PCA e t-SNE em HTML (Plotly).

Municípios com features incompletas são excluídos por cultura; a taxa de exclusão varia conforme a distribuição geográfica de cada lavoura em MG — aspecto discutido com mais detalhe no Capítulo 5.

### 4.6 Módulo de predição

O módulo preditivo estima a `quantidade_produzida` futura por município e cultura (`python -m ml.prediction`). A validação respeita a natureza temporal dos dados: treino com anos ≤ 2019 e teste com 2020–2025, sem embaralhamento da série.

Foram implementados cinco modelos comparativos:

| Modelo | Papel |
|--------|-------|
| Regressão Linear | Baseline interpretável |
| Ridge | Baseline regularizado |
| XGBoost | Modelo não linear com tuning de `max_depth` e `n_estimators` |
| Persistência | Baseline ingênuo: ŷ = y(t−1) |
| linear_within | Exploração de efeito fixo municipal |

As features evoluíram em quatro versões do pipeline (v1 a v4), culminando em um conjunto de 12 variáveis: defasagens temporais (lags 1–3), médias móveis, ano, variação percentual, defasagens de variáveis PAM exógenas (`area_plantada`, `area_colhida`, `rendimento_medio`) e baseline municipal. A versão final (v4) incorpora forward-fill nas variáveis PAM para mitigar lacunas pontuais.

As métricas registradas são MAE, RMSE, R² pooled e R² *within* — esta última mede a capacidade preditiva intra-município, descontando diferenças de escala entre cidades. Os resultados são persistidos em `predicoes` (70.620 linhas na execução v4) e documentados em `docs/cp5-prediction/`.

### 4.7 Sistema RAG e chatbot analítico

A etapa de Recuperação Aumentada por Geração (RAG) transforma os resultados estruturados em conhecimento consultável em linguagem natural. O fluxo implementado segue a arquitetura clássica de RAG:

```mermaid
sequenceDiagram
    participant U as Usuário
    participant S as Streamlit Chat
    participant L as LlamaIndex
    participant V as pgvector
    participant M as LLM (GPT/Gemini)

    U->>S: Pergunta em português
    S->>L: Encaminha consulta
    L->>V: Busca por similaridade (embedding)
    V-->>L: Top-K documentos relevantes
    L->>M: Prompt com contexto recuperado
    M-->>L: Resposta fundamentada
    L-->>S: Texto + citações de fonte
    S-->>U: Resposta exibida no chat
```

#### 4.7.1 Geração de documentos

Para cada par (município, cultura) com produção positiva em MG, o gerador (`rag/documents/generator.py`) compõe um texto analítico estruturado contendo:

- produção média e período com dados disponíveis;
- tendência de crescimento (CAGR);
- classificação de estabilidade (estável, moderada ou volátil, derivada do CV);
- cluster K-Means atribuído;
- previsão do melhor modelo para o ano de teste.

#### 4.7.2 Indexação e consulta

Os documentos são convertidos em embeddings pelo modelo `text-embedding-3-small` (1.536 dimensões) e armazenados em `documentos_rag` com índice HNSW. A orquestração da consulta utiliza LlamaIndex (`rag/query/engine.py`), com geração de resposta via `gpt-4o-mini` ou `gemini-1.5-flash`, configurável por variável de ambiente.

O sistema foi desenhado para responder perguntas como:

- *Qual a tendência da soja em Uberlândia?*
- *Em qual cluster está Patrocínio para café arábica?*
- *Qual a previsão de milho para 2024 em determinado município?*
- *Compare a estabilidade de produção entre municípios de uma região.*

Cada resposta inclui referência às fontes recuperadas, permitindo rastreabilidade — requisito fundamental em contexto acadêmico e de tomada de decisão.

### 4.8 Interface web integrada

A plataforma web foi implementada em Streamlit (`streamlit run app/main.py`) com quatro telas:

| Tela | Funcionalidade |
|------|----------------|
| Dashboard | Mapa de MG (Folium) colorido por cluster, com filtros de cultura e algoritmo |
| Análise Municipal | Série histórica e curva de previsão (Plotly) por município |
| Clusters | Tabela detalhada de agrupamentos e features dos centroides |
| Chat RAG | Interface conversacional com histórico de mensagens |

As consultas ao banco são encapsuladas em `app/queries/`, separando a lógica de apresentação do acesso a dados. A interface consome diretamente as tabelas `clusters`, `predicoes` e `documentos_rag`, garantindo que visualizações e chat reflitam os mesmos resultados dos pipelines de ML.

### 4.9 Organização do repositório e reprodutibilidade

Todo o código-fonte está organizado em módulos Python independentes, com testes espelhando a estrutura de diretórios (`tests/`). A reprodutibilidade é garantida por:

- `RANDOM_STATE = 42` centralizado em `ml/constants.py`;
- versionamento de resultados em `docs/cp{N}-*/results-v*/`;
- decisões de projeto documentadas em ADRs (`docs/decisions/`);
- CI no GitHub Actions (lint, typecheck, testes).

A sequência completa de execução, do dado bruto à interface funcional, é:

```bash
docker compose up -d
alembic upgrade head
python -m etl.pipeline
python -m db.loaders
python -m ml.features
python -m ml.clustering
python -m ml.prediction
python -m rag.pipeline
streamlit run app/main.py
```

---

## 5 RESULTADOS E DISCUSSÃO

Este capítulo apresenta os resultados obtidos com a plataforma desenvolvida e discute suas implicações à luz da literatura e do contexto agrícola mineiro. Os números reportados referem-se às execuções canônicas documentadas em `docs/cp4-clustering/results-v3/` (agrupamento, features 2000–2025) e `docs/cp5-prediction/results-v5/` (predição, teste 2020–2025), salvo indicação em contrário. A v5 da predição não é comparável linha a linha com a v4, porque o teste ganhou um ano.

### 5.1 Cobertura e representatividade dos dados

Minas Gerais possui 853 municípios. A cobertura efetiva varia significativamente entre culturas, reflexo da geografia produtiva do estado — e não de falha do pipeline.

| Cultura | Municípios utilizados | % do estado | Confiabilidade |
|---------|----------------------|-------------|----------------|
| Milho | 850 | 99,6% | Alta — representa MG como um todo |
| Cana-de-açúcar | 832 | 97,5% | Alta |
| Café (total) | 742 | 87,0% | Média |
| Café arábica | 612 | 71,7% | Média |
| Soja | 310 | 36,3% | Média — sub-região sojeira (Triângulo Mineiro e noroeste) |
| Café canephora | 88 | 10,3% | Baixa — cultura marginal em MG |

Esse recorte é consistente com a realidade agrícola: a soja concentra-se em faixa específica do estado; o café canephora (robusta) tem presença residual em MG, sendo dominante no Espírito Santo. Interpretar clusters de soja como perfis de *todo* Minas Gerais seria metodologicamente incorreto; trata-se de segmentação *dentro* da região produtora.

No módulo de predição, a cobertura de teste (2020–2025) segue padrão semelhante: milho (5.057 linhas) e cana-de-açúcar (4.204) lideram em volume de observações; café canephora, com apenas 154 linhas de treino, foi excluído da análise principal por insuficiência amostral.

### 5.2 Resultados do agrupamento

#### 5.2.1 Métricas de qualidade

O K-Means selecionou **k = 2** para todas as seis culturas — o valor com maior Silhouette Score, sem platô alternativo acima de 95% do máximo. Os scores variaram de 0,49 (café arábica) a 0,77 (cana-de-açúcar), com o café canephora como exceção instável (0,81 em apenas 88 municípios):

| Cultura | Silhouette (K-Means) | Silhouette (DBSCAN) | Davies-Bouldin (K-Means) |
|---------|---------------------|---------------------|--------------------------|
| Cana-de-açúcar | 0,767 | 0,777 | 0,620 |
| Soja | 0,724 | 0,700 | 0,620 |
| Milho | 0,708 | 0,747 | 0,689 |
| Café canephora | 0,811 | 0,470 | 0,123 |
| Café (total) | 0,568 | 0,702 | 0,750 |
| Café arábica | 0,490 | 0,655 | 0,834 |

Do ponto de vista estatístico, cana-de-açúcar e milho apresentam agrupamentos de alta qualidade (Silhouette > 0,70). O DBSCAN superou o K-Means em Silhouette e Davies-Bouldin em cinco das seis culturas, sugerindo partições ligeiramente mais coesas — embora, na prática, ambos os algoritmos convergissem para estrutura predominantemente binária.

#### 5.2.2 Interpretação dos perfis

A nomeação automática dos clusters, baseada nos centroides, produziu nomenclatura recorrente em todas as culturas:

| Cluster | Perfil típico |
|---------|---------------|
| 0 | Baixa escala / Baixa produtividade |
| 1 | Alta escala / Alta produtividade |

Essa dicotomia confirma parcialmente a hipótese de segmentação em perfis distintos, mas com nuance importante: os grupos refletem sobretudo **escala de operação** (área plantada, valor da produção, volatilidade absoluta), e não zonas agroecológicas ou padrões de produtividade independentes do tamanho. A análise de componentes principais (PCA) revelou que o primeiro componente explica entre 55% e 59% da variância — direção associada ao eixo volume/escala — indicando que features como `area_media` e `valor_medio`, altamente correlacionadas, comprimem o espaço de agrupamento.

Ainda assim, a distinção entre produtores de menor e maior escala tem relevância prática. Estudos do Censo Agropecuário (IBGE, 2017) documentam forte concentração fundiária e produtiva no agronegócio brasileiro; os clusters capturam essa bimodalidade de forma quantitativa e reprodutível.

#### 5.2.3 Discussão crítica do clustering

Os resultados devem ser lidos com cautela em três dimensões:

1. **Granularidade limitada (k = 2).** Perfis intermediários — municípios de média escala com alta produtividade, por exemplo — não emergem. Explorar k = 3 ou k = 4 manualmente reduziria o Silhouette, mas poderia enriquecer a interpretação agronômica.

2. **Redundância de features.** `volatilidade` e `cv` codificam informação sobreposta; `area_media` e `valor_medio` são estruturalmente correlacionadas. Refinar o conjunto de features é caminho natural para uma próxima iteração.

3. **Cobertura desigual.** Resultados de soja e café canephora não generalizam para todo o estado e devem ser apresentados com esse escopo explícito.

Apesar das limitações interpretativas, o pipeline técnico mostrou-se sólido: padronização, seleção automática de hiperparâmetros, diagnósticos de PCA e flags de alerta (`coverage_warning`, `multicollinearity_warning`) conferem transparência aos resultados — qualidade desejável em trabalho acadêmico.

### 5.3 Resultados da predição

#### 5.3.1 Evolução metodológica

O módulo preditivo passou por quatro versões iterativas. As versões iniciais (v1 e v2) reportavam R² pooled elevados (0,87–0,98), mas R² *within* negativo em todas as culturas — sinal de que os modelos capturavam diferenças de escala *entre* municípios, e não dinâmica temporal *dentro* de cada município. A introdução de features exógenas PAM na v3/v4 — especialmente defasagens de área plantada e colhida — corrigiu parcialmente esse viés.

#### 5.3.2 Métricas finais (v5, teste 2020–2025)

O R² *within* da tabela é o do Ridge, não o do modelo de menor RMSE. A persistência pode vencer em RMSE e ainda ter R² *within* negativo.

| Cultura | Melhor modelo (RMSE) | RMSE | R² pooled | R² within (Ridge) |
|---------|----------------------|------|-----------|-------------------|
| Milho | XGBoost | 9.313 | 0,889 | −0,081 |
| Cana-de-açúcar | Persistência | 73.472 | 0,982 | **+0,123** |
| Soja | Persistência | 14.024 | 0,963 | **+0,331** |
| Café (total) | Ridge | 2.296 | 0,858 | −0,521 |

A métrica R² *within* é a mais adequada para avaliar capacidade preditiva temporal: valores positivos em cana-de-açúcar (+0,12) e soja (+0,33) indicam sinal intra-municipal no Ridge. Esse achado é consistente com a literatura sobre séries agrícolas, marcadas por forte autocorrelação temporal. Os RMSE não se comparam diretamente aos da v4, cujo teste terminava em 2024.

Para o milho, o XGBoost superou os demais modelos em RMSE, embora o R² *within* permaneça negativo. As features de defasagem (`lag_2`, `rolling_mean_3`) concentraram a maior importância no XGBoost, confirmando a relevância da história recente de produção.

#### 5.3.3 O papel da persistência como baseline

Um resultado que merece destaque — e que não representa falha do pipeline — é a competitividade do modelo de persistência (ŷ = y(t−1)). Em cana-de-açúcar e soja, ele foi selecionado como melhor modelo. Isso significa que, para horizontes de um ano, a produção do ano anterior é o melhor preditor da produção atual, superando regressões mais complexas.

Esse comportamento é esperado em séries agrícolas com baixa volatilidade interanual e tendências graduais. Reconhecer a força de baselines simples é, em si, contribuição metodológica: evita que métricas infladas por escala cross-sectional mascarem a ausência de sinal preditivo temporal.

#### 5.3.4 Limitações preditivas

- **Café (total):** R² *within* negativo (−0,52 na v5) sugere que os modelos testados não capturam bem a dinâmica intra-municipal do setor cafeeiro, possivelmente afetado por ciclos bienais e fatores não observados no PAM.
- **Café canephora:** amostra insuficiente (154 linhas de treino) — excluída da análise principal.
- **Avaliação single-step:** previsões encadeadas multi-step degradam o desempenho (soja +22%, cana +41% de RMSE), indicando que o sistema é mais confiável para horizonte de um ano.
- **Features agregadas de CP3** foram intencionalmente excluídas da predição para evitar vazamento temporal.

### 5.4 Resultados do sistema RAG

O pipeline RAG gera documentos analíticos para cada par (município, cultura) com produção positiva em MG, indexados em pgvector para consulta semântica. A arquitetura permite que perguntas em linguagem natural — como *"Qual a tendência da soja em Uberlândia?"* ou *"Em qual cluster está Patrocínio para café arábica?"* — sejam respondidas com base em dados reais do pipeline, e não em conhecimento genérico do modelo de linguagem.

Os critérios de sucesso definidos para o módulo incluem:

| Pergunta de referência | Critério |
|------------------------|----------|
| Tendência da soja em Uberlândia | Mencionar CAGR e município; citar fonte |
| Cluster de Patrocínio (café arábica) | Nome do cluster correto |
| Previsão de milho para 2025 | Valor coerente ou indicação de dado indisponível |
| Comparação de estabilidade entre municípios | Usar classificação de CV do contexto |

A integração com os resultados de CP3 (features), CP4 (clusters) e CP5 (predições) garante que as respostas reflitam o estado atual dos pipelines analíticos. Cada resposta inclui citação das fontes recuperadas, atendendo ao requisito de rastreabilidade.

As limitações do RAG incluem: escopo restrito a MG; um documento por par município–cultura (sem fragmentação fina de séries temporais); dependência de API externa para embeddings e geração; e qualidade condicionada à execução prévia dos pipelines de ML.

### 5.5 A plataforma integrada

A interface Streamlit consolida os resultados dos módulos anteriores em experiência unificada. O mapa interativo de Minas Gerais permite visualizar a distribuição espacial dos clusters por cultura; a tela de análise municipal exibe séries históricas sobrepostas às previsões; e o chat RAG democratiza o acesso aos insights para usuários sem conhecimento em SQL ou Python.

Do ponto de vista do objetivo geral do TCC, a plataforma cumpre o propósito de integrar análise descritiva, agrupamento, predição e consulta semântica em um único sistema — ainda que o checkpoint de integração ponta a ponta (CP9) permaneça em finalização.

### 5.6 Síntese da discussão

Os resultados confirmam parcialmente a hipótese central: é possível segmentar municípios mineiros em perfis produtivos distintos e gerar previsões e consultas analíticas a partir de séries históricas da PAM. Contudo, a pesquisa revelou nuances que enriquecem a discussão acadêmica:

1. **Agrupamento captura escala, não apenas perfil agronômico.** A estrutura binária (pequeno vs grande produtor) é estatisticamente robusta, mas agronomicamente simplificada.

2. **Métricas de predição exigem leitura cuidadosa.** R² pooled alto pode mascarar ausência de sinal temporal; R² *within* é indicador mais honesto para séries municipais.

3. **Baselines simples são competitivos.** A persistência interanual não deve ser descartada como "modelo trivial" — é, frequentemente, o melhor preditor disponível.

4. **Cobertura varia por cultura.** Generalizações estaduais são válidas para milho e cana-de-açúcar; devem ser contextualizadas para soja e café.

5. **RAG viabiliza consulta semântica sobre dados estruturados.** A combinação de embeddings, banco vetorial e LLM amplia o alcance da plataforma para além de dashboards estáticos.

---

## 6 CONCLUSÃO

Este trabalho apresentou o desenvolvimento da plataforma **Aquele Trem**, sistema inteligente voltado à análise, agrupamento, predição e consulta semântica da produção agrícola municipal de Minas Gerais, com base exclusiva nos dados da Pesquisa Agrícola Municipal (PAM) do IBGE para o período de 2000 a 2025.

### 6.1 Síntese do que foi realizado

O objetivo geral — desenvolver uma plataforma integrada capaz de processar séries históricas agrícolas para fornecer análises descritivas, agrupamentos inteligentes e previsões relacionadas à dinâmica produtiva dos municípios mineiros — foi atendido na estrutura principal do sistema. Concretamente:

- Foi implementado um **pipeline de engenharia de dados** que extrai, normaliza e valida 259.272 registros da tabela SIDRA 5457, com tratamento rigoroso de sentinelas e relatório de qualidade.

- Foi construída uma **camada de persistência** em PostgreSQL com pgvector, modelando municípios, culturas, produção, features, clusters, predições e documentos RAG.

- Foi desenvolvida **engenharia de features** com seis indicadores por município e cultura, incluindo CAGR robusto por regressão log-linear.

- Foram aplicados algoritmos de **agrupamento** (K-Means e DBSCAN) para seis culturas, com métricas de validação e visualizações interativas; cana-de-açúcar e milho apresentaram Silhouette superior a 0,70.

- Foram treinados e comparados **cinco modelos preditivos** com validação temporal estrita, identificando sinal preditivo real (R² *within* positivo) em cana-de-açúcar e soja.

- Foi implementado um **sistema RAG** com LlamaIndex e pgvector, capaz de responder perguntas analíticas em português com citação de fontes.

- Foi entregue uma **interface web** em Streamlit com mapa, séries temporais, tabelas de clusters e chat integrado.

### 6.2 Contribuições

Do ponto de vista científico, as principais contribuições deste trabalho são:

1. **Pipeline reprodutível** para transformação de dados PAM/IBGE em indicadores analíticos, agrupamentos e previsões municipais — documentado em código, testes e ADRs.

2. **Evidência empírica** de que métricas pooled podem superestimar desempenho preditivo em painéis municipais, e que R² *within* é indicador mais adequado para avaliar modelos em séries agrícolas.

3. **Abordagem integrada** que combina aprendizado de máquina clássico (clustering, regressão, XGBoost) com RAG para consulta semântica — democratizando o acesso a insights antes restritos a analistas com ferramentas técnicas.

4. **Transparência metodológica** por meio de versionamento de experimentos, flags de diagnóstico e análises críticas arquivadas, adequadas para defesa acadêmica.

### 6.3 Limitações

O estudo reconhece limitações que delimitam o escopo das conclusões:

- **Fonte única de dados:** apenas PAM/IBGE; variáveis climáticas, de mercado e de solo não foram incorporadas.

- **Agrupamento com k = 2:** perfis intermediários não emergem; clusters refletem escala mais que zona agroecológica.

- **Cobertura desigual entre culturas:** soja e café canephora não representam todo o estado.

- **Predição de horizonte curto:** modelos são mais confiáveis para previsão de um ano; degradação em cenários multi-step.

- **Dependência de APIs externas** para embeddings e geração de texto no módulo RAG.

- **Integração ponta a ponta (CP9)** ainda em finalização no momento da redação.

### 6.4 Trabalhos futuros

Como continuidade natural desta pesquisa, sugere-se:

1. Refinar o conjunto de features de clustering, removendo redundâncias e explorando k > 2 com validação agronômica.

2. Incorporar variáveis exógenas adicionais do próprio PAM (rendimento, valor) em modelos preditivos para café e milho.

3. Avaliar modelos específicos para séries temporais (ARIMA, Prophet) como comparativo aos regressores implementados.

4. Implementar chunking temporal nos documentos RAG para consultas mais granulares sobre períodos específicos.

5. Evoluir a interface para arquitetura desacoplada (API + frontend) conforme planejamento original, mantendo o núcleo analítico.

6. Estender a análise para outros estados do Sudeste já presentes na base processada.

### 6.5 Considerações finais

A agricultura mineira gera um volume crescente de dados que, por si só, não se transformam em conhecimento acionável. A plataforma Aquele Trem demonstra que é possível — com técnicas acessíveis de ciência de dados e inteligência artificial — construir um sistema que organiza, segmenta, prevê e torna consultável a produção agrícola municipal de Minas Gerais.

Os resultados não apontam para modelos perfeitos; apontam para um caminho honesto de análise, no qual limitações são documentadas, baselines são respeitados e métricas são escolhidas conforme a pergunta de pesquisa. Essa postura, mais do que qualquer número isolado, representa a contribuição que este trabalho aspira oferecer ao campo da inteligência artificial aplicada ao agronegócio regional.

---

*Documento gerado com base na implementação do repositório `aquele-trem` e na documentação de experimentos em `docs/`. Versão: julho/2026.*
