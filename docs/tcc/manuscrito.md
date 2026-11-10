# Aquele Trem

Fonte de trabalho a partir da transcrição de `Trabalho_andre.silva - Google Docs.pdf` (1º de novembro de 2026). Conteúdo alinhado às execuções vigentes: agrupamento `docs/cp4-clustering/results-v5/report.json` e predição `docs/cp5-prediction/results-v6/report.json` (ADR 011, teste 2020–2025). O teste de sensibilidade do agrupamento está em `docs/cp4-clustering/results-v6/` (ADR 013). A partição principal continua sendo a v5.

Formato de trabalho, sem modelo visual do IFTM. O parecer de revisão ao final deste arquivo fica fora do corpo exportado. A sequência de comandos de reprodução está no Apêndice A.

Autor: André Luiz Vicente Silva. Orientador: Carlos Magno Queiroz. Coorientador: Clarimundo Machado Jr. IFTM, Campus Uberlândia Centro, 2026.

Folha de aprovação ainda com data “XX de xxxxxxxxxx de 2026” e dois convites “Prof. Dr. Nome Completo, IFTM”.

Título: Aquele Trem: análise, agrupamento e predição da produção agrícola municipal de Minas Gerais com aprendizado de máquina e consulta fundamentada em dados.

---

# Resumo

A leitura da Produção Agrícola Municipal (PAM) do IBGE em Minas Gerais demanda instrumentos que articulem segmentação de unidades espaciais, previsão temporal e consulta fundamentada em dados estruturados. Este trabalho desenvolve e avalia a plataforma Aquele Trem a partir da tabela SIDRA 5457, no período de 2000 a 2025, para soja, milho, cana-de-açúcar, café total, café arábica e café canephora. O extrato processado reúne 1.662 municípios identificados no Sudeste e 259.272 registros; as análises de agrupamento e predição concentram-se nos 853 municípios de Minas Gerais. A solução integra engenharia de dados, K-Means, DBSCAN, modelos de regressão e um catálogo de consultas em que os números provêm de ferramentas SQL parametrizadas, sem geração livre de SQL pelo modelo de linguagem. Na partição principal, o K-Means selecionou K = 2 nas seis culturas, mas os grupos refletiram sobretudo a escala de produção, sem evidência de perfis multivariados robustos independentes dessa escala. No teste one-step de 2020–2025, nenhum dos modelos supervisionados selecionados pelo RMSE de validação em 2018–2019 superou a persistência em MAE; milho, café total e café arábica apresentaram RMSE menor, ainda com MAE superior. Café arábica e canephora dispõem de treino com features completas apenas em 2017–2019. A consulta estruturada responde a um catálogo fechado e recusa clima, preço e anos fora de 2000–2025; um ramo documental atende perguntas de glossário e perfil. A contribuição metodológica está no protocolo de avaliação: R² pooled elevado não constitui evidência de capacidade preditiva intra-municipal, e cada número apresentado pela consulta estruturada é rastreável ao valor devolvido pela ferramenta.

Palavras-chave: inteligência artificial; aprendizado de máquina; agricultura; Minas Gerais; consulta estruturada; fundamentação numérica.

# Abstract

Municipal agricultural statistics for Minas Gerais require tools that combine spatial segmentation, temporal forecasting, and grounded querying of structured data. This work develops and evaluates the Aquele Trem platform from IBGE PAM table SIDRA 5457, covering 2000–2025 and six crops: soybeans, corn, sugarcane, total coffee, arabica, and canephora. The processed extract contains 1,662 identified municipalities in Southeast Brazil and 259,272 rows; clustering and prediction focus on the 853 municipalities of Minas Gerais. The system integrates data engineering, K-Means, DBSCAN, regression models, and a closed query catalog in which numbers come from parameterized SQL tools; the language model does not write SQL. In the main partition, K-Means selected K = 2 for every crop, but the groups mainly reflected production scale rather than robust multivariate profiles independent of scale. In the 2020–2025 one-step test, none of the supervised models selected by the lowest 2018–2019 validation RMSE beat persistence on MAE. Corn, total coffee, and arabica improved RMSE while retaining higher MAE. Arabica and canephora have complete training features only for 2017–2019. The structured query path answers a closed catalog and refuses climate, prices, and years outside 2000–2025, while a secondary document-retrieval path handles glossary and profile questions. The methodological contribution is the evaluation protocol: a high pooled R² is not evidence of intra-municipal forecasting skill, and every number produced by the structured query is traceable to the tool output.

Keywords: artificial intelligence; machine learning; agriculture; Minas Gerais; structured querying; numerical grounding.

# 1 Introdução

A agricultura constitui um dos pilares da economia de Minas Gerais, com liderança nacional no café e participação relevante em soja, milho e cana-de-açúcar. A leitura municipal dessa produção depende da Pesquisa Agrícola Municipal (PAM) do IBGE, tabela SIDRA 5457 (IBGE, 2026). O problema científico tratado neste trabalho é a articulação de três tarefas clássicas sobre um painel espaço-temporal: (i) segmentação não supervisionada de unidades espaciais heterogêneas; (ii) previsão de séries em painel confrontada a um baseline ingênuo; e (iii) geração de respostas fundamentadas em dados estruturados (Lewis et al., 2020; Ji et al., 2023).

A plataforma Aquele Trem cobre o período 2000–2025 e as culturas soja, milho, cana-de-açúcar, café total, café arábica e café canephora. O extrato do Sudeste contém 1.662 municípios identificados e 259.272 linhas (1.662 × 6 × 26). Esse total não deve ser confundido com o recorte analítico de Minas Gerais, formado por 853 municípios. A unidade de análise é o par município–cultura.

**Justificativa.** A PAM é a série anual oficial de lavoura municipal, porém sua leitura agregada obscurece heterogeneidade local e convida interpretações otimistas de métricas de ajuste. Uma plataforma integrada permite auditar agrupamentos, comparar previsões à persistência e citar números rastreáveis à tabela, reduzindo o risco de alucinação numérica em interfaces conversacionais (Ji et al., 2023).

**Delimitação.** A única fonte de dados analíticos é a SIDRA 5457. Não se incorporam clima, preço de mercado, sensoriamento remoto nem outras APIs. O recorte principal é Minas Gerais; o ETL também processa São Paulo, Rio de Janeiro e Espírito Santo. O chat restringe-se a municípios mineiros, às seis culturas, às cinco variáveis PAM e aos anos 2000–2025. Clima, preço, município de outro estado e ano a partir de 2026 são recusados. Os moldes de pergunta estão em `docs/tcc/perguntas.md`.

**Hipóteses.** Formuladas como proposições testáveis:

- **H1.** As variáveis históricas da PAM distinguem perfis produtivos multivariados que não se reduzem à escala. Critério de refutação: área, valor e volatilidade absoluta dominam a partição principal e, quando essas variáveis são retiradas, não emerge estrutura alternativa robusta.
- **H2.** O melhor modelo supervisionado de cada cultura, selecionado pelo RMSE de validação em 2018–2019, supera a persistência ŷ(t) = y(t−1) em erro absoluto médio (MAE) no teste temporal. Critério de refutação: o modelo supervisionado selecionado não apresenta MAE inferior ao da persistência.
- **H3.** A consulta em linguagem natural fundamenta-se no valor da tabela. Critério de aceitação parcial: acordo com gabarito interno no catálogo fechado; ausência de avaliação externa impede generalização.

**Problema de pesquisa.** Em que medida uma plataforma baseada exclusivamente na PAM consegue identificar perfis produtivos, prever a produção municipal melhor que a persistência e responder a perguntas com números rastreáveis à fonte?

O objetivo geral é desenvolver e avaliar uma plataforma integrada para essas três tarefas. Os objetivos específicos são: (i) construir um painel auditável da PAM; (ii) agrupar municípios por cultura e interpretar a estrutura obtida; (iii) comparar modelos supervisionados com a persistência sob separação temporal; e (iv) avaliar uma consulta em linguagem natural cujo número seja rastreável à tabela. Neste sistema, o número não deriva de trecho recuperado por similaridade semântica: ele é calculado por ferramenta SQL, e o modelo de linguagem apenas narra fatos já devolvidos (ADR 007). Essa distinção conecta a consulta estruturada ao ramo documental inspirado na recuperação textual de Lewis et al. (2020).

A organização do texto acompanha essa cadeia: o Capítulo 2 fundamenta agrupamento, predição em painel e fundamentação factual; o Capítulo 3 fixa o delineamento e as ameaças à validade; o Capítulo 4 descreve a implementação módulo a módulo; o Capítulo 5 confronta H1–H3 com as execuções arquivadas; e o Capítulo 6 retoma objetivos, hipóteses e limites.

# 2 Referencial teórico

## 2.1 A PAM em Minas Gerais

A PAM é a pesquisa anual do IBGE sobre a lavoura municipal (IBGE, 2026). A série utilizada cobre 2000–2025 e registra área plantada, área colhida, quantidade produzida, rendimento médio e valor da produção. O extrato empregado não traz código de município; a identidade é o par nome e UF. O Censo Agropecuário 2017 descreve a estrutura dos estabelecimentos e não substitui a série anual da PAM (IBGE, 2019).

## 2.2 Princípios de agrupamento

O agrupamento é um problema mal posto: múltiplas partições podem ser coerentes sob critérios distintos (Jain, 2010). K-Means minimiza a distância a centroides sob K fixo (MacQueen, 1967). DBSCAN forma grupos por densidade e admite ruído (Ester et al., 1996). Critérios internos — silhueta (Rousseeuw, 1987), Davies-Bouldin (Davies; Bouldin, 1979) e Calinski-Harabasz (Caliński; Harabasz, 1974) — medem homogeneidade intra-grupo e separação inter-grupo na mesma amostra em que a partição foi ajustada. Neste trabalho, o K é o maior valor de silhueta entre 2 e 10; essa silhueta é, portanto, in-sample e não constitui validação externa da estrutura. Como a hipótese H1 trata de perfis derivados da PAM, sua análise se limita à estabilidade e ao significado das partições nesse espaço de variáveis, sem extrapolação para zonas agroecológicas.

## 2.3 Princípios de predição em painel

Em dados de painel, a variância entre unidades (municípios de tamanhos distintos) e a variação temporal intra-unidade não coincidem (Baltagi, 2021). O R² pooled pode ser elevado apenas pela heterogeneidade de escala; o R² within, após remover a média do município, avalia se o modelo acompanha o ano. A persistência ŷ(t) = y(t−1) é o baseline ingênuo de referência (Hyndman; Athanasopoulos, 2021). MAE e RMSE medem erro em toneladas. A seleção de modelo e a estimação de desempenho em séries temporais exigem respeito à ordem temporal, sob pena de vazamento de informação (Bergmeir; Benítez, 2012; Cerqueira; Torgo; Mozetič, 2020; Hastie; Tibshirani; Friedman, 2009). Neste trabalho, o modelo supervisionado usado para testar H2 é o de menor RMSE de validação em 2018–2019, com ajuste em ano ≤ 2017; o RMSE do teste 2020–2025 não participa da escolha (ADR 011). A persistência permanece como referência externa a essa seleção científica, embora o artefato operacional também a inclua na escolha do método exibido.

## 2.4 Fundamentação factual na geração de linguagem

Lewis et al. (2020) formalizam a recuperação aumentada por geração (RAG) para tarefas intensivas em conhecimento. Em geradores de linguagem, a alucinação — conteúdo não sustentado pela fonte — permanece risco central (Ji et al., 2023). Neste sistema, a tonelada não provém do trecho recuperado: um parser de regras escolhe a ferramenta, a ferramenta executa SQL com parâmetros e o modelo apenas redige a frase com os fatos já devolvidos. Se a frase contém número ausente na ferramenta, a narrativa é omitida. Denomina-se número citado essa fundamentação numérica por ferramenta (numerical grounding). Essa formulação ancora H3: o critério de sucesso não é a fluência da resposta, e sim a coincidência entre o número apresentado e o valor da tabela.

## 2.5 Trabalhos relacionados

Van Klompenburg, Kassahun e Catal (2020) revisam previsão de safra com aprendizado de máquina e observam predominância de covariáveis climáticas e de solo. O presente trabalho delimita-se à PAM, sem clima, e enfatiza o confronto explícito com a persistência.

Aparecido e Rolim (2018) modelam a produtividade de café arábica em Minas Gerais com déficit hídrico, calibrando anos de alta e baixa produtividade em razão da bienalidade. Freitas et al. (2024) aplicam Random Forest e XGBoost à produtividade de arábica em Minas Gerais e incluem indicador de bienalidade. Este TCC não modela clima nem bienalidade como feature; discute a bienalidade apenas como hipótese interpretativa do desempenho da persistência no café.

Na avaliação temporal, Bergmeir e Benítez (2012) e Cerqueira, Torgo e Mozetič (2020) alertam para dependência temporal e não estacionariedade na estimação de desempenho. O protocolo adotado (treino ≤ 2019; seleção em 2018–2019; teste 2020–2025) alinha-se a essa literatura. Baltagi (2021) fundamenta a distinção entre variação entre e dentro das unidades, traduzida aqui em R² pooled e R² within.

Na consulta, Lewis et al. (2020) recuperam trechos textuais; Ji et al. (2023) sistematizam a alucinação. A contribuição deste trabalho é deslocar o número da narrativa para a ferramenta SQL (ADR 007), medindo acordo com gabarito interno e declarando a ausência de avaliador externo. Assim, a revisão teórica sustenta três decisões metodológicas conectadas: interpretar agrupamentos com cautela, comparar previsões com um baseline temporal e separar recuperação documental de cálculo numérico.

# 3 Metodologia

A pesquisa é aplicada, quantitativa e experimental, com delineamento comparativo contra baselines. A fonte única é a tabela SIDRA 5457. A carga inclui os quatro estados do Sudeste. O café total já agrega arábica e canephora; somar as três séries conta a lavoura duas vezes.

**Unidade de análise.** Par município–cultura, com medidas anuais da PAM. A identidade municipal é o par nome e UF.

**Variáveis.** Cinco medidas PAM; features de perfil histórico (produtividade média, CAGR log-linear, volatilidade, CV, área média, valor médio); features temporais de predição (lags, médias móveis, defasagens de área e rendimento, baseline municipal).

**Critérios de avaliação.** No agrupamento, utilizam-se silhueta in-sample, Davies-Bouldin, Calinski-Harabasz, tamanhos dos grupos e teste de sensibilidade sem as variáveis de escala. Na predição, MAE e RMSE são medidos em toneladas, acompanhados de R² pooled e R² within. O melhor modelo supervisionado por cultura é escolhido pelo RMSE de validação e comparado com a persistência no teste; o artefato operacional também pode selecionar a própria persistência como método de menor RMSE de validação. Na consulta, medem-se acordo de intenção e de ferramenta com gabarito interno e fidelidade ponta a ponta em uma amostra do catálogo.

**Ameaças à validade.** Interna: silhueta na mesma matriz que escolhe K; split temporal único; janela de validação de dois anos. Externa: cobertura incompleta em soja e canephora; ausência de frases externas no chat; seis municípios a menos no extrato do Sudeste do que os 1.668 esperados na malha regional, discrepância ainda não auditada. De construto: features de escala induzem partição por magnitude; a avaliação principal é one-step e usa lags observados no período de teste; séries de arábica e canephora com features completas só em 2017–2019 limitam a leitura preditiva dessas culturas.

A implementação utiliza Python 3.12, PostgreSQL 16, Scikit-learn, XGBoost e Streamlit. O pgvector armazena documentos analíticos e embeddings. Não há API FastAPI nem interface React na execução entregue. Conforme a convenção do SIDRA, `-` representa zero absoluto, `..` indica valor que não se aplica e `...` indica valor não disponível; no processamento, o primeiro torna-se 0,0 e os dois últimos tornam-se nulos. O símbolo `X`, usado pelo SIDRA para valor inibido, não integra o mapa de sentinelas desta execução e deve ser tratado como limitação caso apareça em novo extrato. O painel processado tem 259.272 linhas na chave município–ano–cultura, com as cinco variáveis em colunas. A reprodutibilidade é apoiada pelos artefatos arquivados, pelas ADRs e pelos comandos do Apêndice A (Wilkinson et al., 2016). O Capítulo 4 detalha como essas decisões se materializam no software; o Capítulo 5 avalia o que elas permitem concluir.

# 4 Desenvolvimento

Este capítulo materializa o delineamento do Capítulo 3. Em vez de tratar ETL, agrupamento, predição e consulta como peças isoladas, descreve o encadeamento que leva do CSV wide da SIDRA 5457 às hipóteses H1–H3. Os requisitos de projeto — separação de responsabilidades, idempotência, rastreabilidade e determinismo — servem à auditoria científica dos resultados. A construção seguiu checkpoints sequenciais (CP0 a CP8; não há CP7), cada um fechando uma entrega verificável.

## 4.1 Visão geral da arquitetura

O fluxo em camadas transforma o CSV wide da SIDRA 5457 em painel normalizado, persiste-o em banco relacional, alimenta features, agrupamento e predição e, por fim, expõe consulta e visualização. O recorte analítico principal é Minas Gerais; o ETL processa também SP, RJ e ES. Essa sequência garante que todos os módulos posteriores consumam o mesmo contrato de dados e que as evidências do Capítulo 5 sejam rastreáveis a uma única fonte.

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

Tabela 2 — Tratamento de sentinelas do IBGE (convenções SIDRA).

| Sentinela no CSV | Significado no SIDRA | Tratamento neste trabalho |
| --- | --- | --- |
| `-` | Zero absoluto | Convertido para 0,0 |
| `..` | Valor não se aplica | Convertido para nulo |
| `...` | Valor não disponível | Convertido para nulo |

O símbolo `X` (valor inibido para preservar o informante) não entra no mapa de sentinelas desta execução; se aparecer em extrato futuro, deverá ser tratado explicitamente. Após a limpeza, aplica-se filtro regional ao Sudeste. O resultado totaliza 259.272 linhas (1.662 × 6 × 26), acompanhado de relatório de qualidade. A contagem corresponde aos municípios identificados no extrato, não à totalidade oficial de 1.668 municípios da região; a diferença de seis casos permanece como limitação de cobertura. O pipeline é determinístico e coberto por testes automatizados. Esse painel constitui a entrada única da persistência e das etapas analíticas seguintes.

Figura 2 — ETL da SIDRA 5457: blocos, sentinelas, filtro do Sudeste e painel de 259.272 linhas.

```mermaid
flowchart TD
  bloco["blocos Variável - no CSV wide"] --> longo["painel município-ano-cultura"]
  longo --> traco["- convertido para 0.0"]
  longo --> conf[".. convertido para nulo, não se aplica"]
  longo --> na["... convertido para nulo, não disponível"]
  traco --> filtro["filtro regional: Sudeste"]
  conf --> filtro
  na --> filtro
  filtro --> parquet["Parquet: 259.272 linhas"]
```

## 4.3 Camada de persistência

Os dados normalizados são carregados em PostgreSQL com pgvector. As migrações são versionadas com Alembic; a carga é idempotente. O índice HNSW em embeddings acelera a busca vetorial do ramo documental. A infraestrutura local é provisionada via Docker Compose, com configuração externa ao código. A persistência relacional conecta o ETL às features e garante que agrupamento, predição, visualizações e consulta estruturada partam das mesmas chaves.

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

Antes do agrupamento, cada par município–cultura recebe um perfil numérico da série 2000–2025 (ADR 006). Essas features agregadas descrevem o histórico do município e alimentam H1; elas não entram na matriz de predição, justamente para evitar vazamento de informação futura no teste temporal (ADR 002). O CAGR por regressão log-linear (ADR 001) reduz a dependência de dois valores extremos, embora ainda seja sensível à cobertura da série. O resultado esperado em `features_ml` é 9.972 linhas (1.662 × 6). Após o recorte para Minas Gerais e a exclusão de perfis incompletos, a amostra efetivamente agrupada é a coluna Usados do Capítulo 5: 3.434 pares, diante do teto de 5.118 (853 × 6). Assim, o módulo de features bifurca o painel anual em duas representações: perfil transversal para agrupamento e, mais adiante, lags temporais para predição.

Tabela 4 — Features do perfil município–cultura.

| Feature | Descrição | Fórmula |
| --- | --- | --- |
| produtividade_media | Rendimento médio histórico | Média de rendimento_medio |
| cagr | Taxa composta de crescimento | exp(β) − 1, OLS log-linear sobre anos com produção positiva |
| volatilidade | Oscilação da produção | Desvio-padrão amostral de quantidade_produzida |
| cv | Estabilidade relativa | σ / μ da produção |
| area_media | Escala de plantio | Média de area_plantada |
| valor_medio | Valor econômico médio nominal | Média de valor_producao, em R$ 1.000 correntes |

Figura 3 — Features do par município–cultura. A partição principal usa as seis colunas; o teste de sensibilidade (seção 5.2.1) retém produtividade média, CAGR e CV.

```mermaid
flowchart TD
  serie["série histórica 2000–2025"] --> pm["produtividade_media"]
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

O agrupamento segmenta municípios mineiros cultura a cultura. As features são padronizadas com StandardScaler. O K-Means seleciona K ∈ {2,…,10} pela maior silhueta in-sample; a curva de inércia permanece no relatório para auditoria e não escolhe o K. O DBSCAN percorre a grade eps ∈ {0,3; 0,5; 0,7; 1,0; 1,5; 2,0} e min_samples ∈ {3; 5; 10}, descartando configurações com mais de 15% de ruído. O limite é uma decisão operacional, não um valor universal, e restringe comparações a partições que preservem ao menos 85% da amostra. As métricas são Silhouette, Davies-Bouldin e Calinski-Harabasz, acompanhadas de diagnósticos de PC1 e cobertura. Municípios com features incompletas são excluídos por cultura.

O K-Means fornece a partição operacional porque atribui todos os casos elegíveis e produz centroides diretamente interpretáveis pela interface; o DBSCAN funciona como contraste de densidade, não como vencedor automático pela maior silhueta. A partição principal grava em `clusters` e alimenta a interface, enquanto o teste de sensibilidade sem features de escala não grava em `clusters`. Desse modo, o módulo entrega perfis históricos ao sistema, mas não interfere na matriz temporal usada pela predição.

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

O módulo estima `quantidade_produzida` por município e cultura a partir do painel anual, independentemente dos rótulos produzidos pelo agrupamento. A validação respeita a ordem temporal (Bergmeir; Benítez, 2012; Cerqueira; Torgo; Mozetič, 2020): treino com ano ≤ 2019 e teste 2020–2025, sem embaralhamento. Para responder a H2, seleciona-se o modelo supervisionado de menor RMSE de validação em 2018–2019, com ajuste em ano ≤ 2017, e compara-se seu MAE de teste com o da persistência. O artefato operacional `best_model` aplica o mesmo critério a todos os métodos, inclusive à persistência; por isso, ela própria é selecionada para milho e canephora. Em nenhum caso o RMSE de teste participa da escolha (ADR 011).

A execução analisada é `docs/cp5-prediction/results-v6/report.json` (`run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`, gerado em 2026-10-24), com 84.255 linhas persistidas em `predicoes`. A escolha pelo RMSE de teste, usada em execução anterior, não é a reportada.

Tabela 5 — Modelos comparativos.

| Modelo | Papel |
| --- | --- |
| Regressão Linear | Baseline interpretável |
| Ridge | Baseline regularizado (alphas 0,1; 1; 10; 100) |
| XGBoost | Modelo não linear; grade de max_depth ∈ {2,3,4,5} e early stopping (Chen; Guestrin, 2016) |
| Persistência | Baseline ingênuo: ŷ = y(t−1) |
| linear_within | Exploração com alvo descentrado pela média municipal; não equivale ao estimador within convencional |

O conjunto supervisionado compreende 11 variáveis: lags 1–3, médias móveis 3 e 5, ano, variação percentual, defasagens de área plantada, área colhida e rendimento médio, e baseline municipal (média de treino). Todas as variáveis temporais referentes ao ano t são construídas com informação anterior a t. Forward-fill nas variáveis PAM mitiga lacunas pontuais usando apenas valores passados (ADR 005). Café arábica e canephora só apresentam linhas de treino com lags completos em 2017–2019, o que limita a leitura dessas duas culturas. O modelo `linear_within` permanece no relatório como exploração; por não implementar a transformação within completa das covariáveis, fica fora da seleção usada para H2.

A avaliação principal é one-step: para cada ano do teste, os lags vêm da história real disponível até o ano anterior. Ela mede previsão anual condicionada ao histórico observado, e não uma trajetória de seis anos produzida em 2019. Em diagnóstico separado, a simulação multi-step alimenta o lag seguinte com a produção prevista e congela área e rendimento no último ano de treino (ADR 011); por responder a outra pergunta e usar hipóteses adicionais, esse diagnóstico não substitui a tabela do Capítulo 5. Os resultados numéricos dessa comparação alimentam a discussão de H2 no Capítulo 5 e também os documentos do ramo secundário de consulta.

## 4.7 Consulta: número citado e ramo documental

A consulta consome o mesmo banco produzido pelo ETL e combina dois caminhos (Figura 5). O caminho principal — e a contribuição — é o da consulta estruturada com número citado: parser de regras, ferramenta SQL parametrizada, fatos devolvidos e narrativa condicionada à presença de cada número na ferramenta (ADR 007). Sem chave de API, o número ainda é exibido. Com chave, a narrativa só permanece se cada número da frase estiver na ferramenta; caso contrário, a frase é omitida. O modelo de linguagem não escreve SQL.

O caminho secundário transforma resultados de features, agrupamento e predição em documentos analíticos por município e cultura, gera embeddings (`text-embedding-3-small`) e recupera trechos para perguntas sem ferramenta dedicada, como glossário e perfil. Esse ramo aproxima-se da RAG textual de Lewis et al. (2020); produção, ranking e backtest dependem da consulta estruturada, não da recuperação semântica. Portanto, “RAG” descreve apenas o ramo documental, enquanto “consulta fundamentada por ferramentas” descreve o mecanismo numérico principal.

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

Os documentos incluem produção média, CAGR, estabilidade (CV), cluster da partição principal e a previsão do método selecionado pelo artefato operacional para o ano de teste. A orquestração admite `gpt-4o-mini` ou `gemini-1.5-flash`, configurável por ambiente.

## 4.8 Interface web integrada

A interface Streamlit expõe Dashboard (mapa por cluster), Análise Municipal (série e previsão), Clusters (centroides) e Chat. Ela não recalcula modelos: consome as tabelas geradas pelo ETL, pelo agrupamento e pela predição, além das respostas da consulta estruturada e do ramo documental. As consultas ao banco encapsulam-se em camada de acesso a dados, de modo que visualizações e chat reflitam os mesmos resultados dos pipelines discutidos no Capítulo 5.

## 4.9 Organização e reprodutibilidade

A reprodutibilidade é apoiada por `RANDOM_STATE = 42`, versionamento de resultados em `docs/cp{N}-*/results-v*/`, ADRs e CI (lint, typecheck, testes), em espírito alinhado aos princípios FAIR de rastreabilidade (Wilkinson et al., 2016). A sequência completa de execução consta do Apêndice A. Assim, a arquitetura do Capítulo 4 fecha o caminho do dado bruto à evidência auditável, preparando a leitura crítica dos resultados.

Figura 6 — Sequência de execução, do dado bruto à interface (detalhe no Apêndice A).

```mermaid
flowchart TD
  c1["1. infraestrutura e migrações"] --> c2["2. ETL e carga"]
  c2 --> c3["3. features, agrupamento e predição"]
  c3 --> c4["4. documentos e interface"]
```

# 5 Resultados e discussão

Este capítulo responde às hipóteses do Capítulo 1 com as execuções produzidas pela cadeia do Capítulo 4. Os números provêm de artefatos arquivados. Agrupamento principal: `docs/cp4-clustering/results-v5/report.json` (`run_id` `bb80da1c-965e-4fa3-a3d3-7d16d298a1c9`). Predição: `docs/cp5-prediction/results-v6/report.json` (`run_id` `d40ad180-f683-4b61-b186-036987aa9bd2`). A silhueta é in-sample. As seções 5.1–5.2 tratam de H1; a seção 5.3, de H2; a seção 5.4, de H3.

## 5.1 Cobertura

**Achado.** Embora o banco contenha 1.662 municípios identificados no Sudeste, o agrupamento utiliza os 853 de Minas Gerais. Em toda cultura, usados mais descartados somam 853. Soja e canephora apresentam cobertura particularmente baixa e, por isso, seus grupos não representam o conjunto do estado.

Tabela 6 — Cobertura e métricas do K-Means na partição principal.

| Cultura | Usados | Descartados | K | Silhouette | Davies-Bouldin | Calinski-Harabasz | PC1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | 310 | 543 | 2 | 0,724 | 0,620 | 160,3 | 0,591 |
| Milho | 850 | 3 | 2 | 0,708 | 0,689 | 448,2 | 0,587 |
| Café total | 742 | 111 | 2 | 0,568 | 0,750 | 373,9 | 0,568 |
| Café arábica | 612 | 241 | 2 | 0,490 | 0,834 | 291,7 | 0,567 |
| Café canephora | 88 | 765 | 2 | 0,811 | 0,123 | 49,4 | 0,559 |
| Cana-de-açúcar | 832 | 21 | 2 | 0,767 | 0,620 | 478,1 | 0,559 |

**Interpretação.** PC1 situa-se entre 0,559 e 0,591. O aviso operacional de concentração só dispara acima de 0,60; a soja em 0,591 não o acende, embora esteja próxima do limite. O descarte mistura municípios sem produção e municípios cuja série não fornece valores suficientes para todas as features. Assim, as métricas das seções seguintes descrevem apenas os casos usados, e não todos os 853 municípios.

## 5.2 O que o agrupamento separa

**Achado.** K = 2 nas seis culturas; o platô da silhueta é [2]. Os nomes automáticos são “Baixa escala / Baixa produtividade” e “Alta escala / Alta produtividade” (na cana a ordem dos adjetivos inverte). O grupo alto é pequeno: soja 12 de 310; milho 29 de 850; café total 83 de 742; arábica 76 de 612; cana 23 de 832; canephora 1 de 88 (Santa Rita do Itueto). Nesse último caso, a silhueta de 0,811 expressa principalmente a separação de um ponto isolado, não evidência de dois perfis gerais de canephora.

**Evidência complementar.** DBSCAN supera o K-Means em silhueta em milho (0,747 contra 0,708), café total (0,702 contra 0,568), arábica (0,655 contra 0,490) e cana (0,777 contra 0,767). Na soja o K-Means fica à frente (0,724 contra 0,700); no canephora, muito à frente (0,811 contra 0,470).

**Interpretação.** A seleção de K = 2 por silhueta máxima sobre variáveis que incluem área, valor nominal e volatilidade em toneladas tende a isolar casos de grande magnitude (Jain, 2010). A leitura sustentada é a de um eixo de escala com grupo alto pequeno, e não a de perfis produtivos multivariados independentes da escala. Embora o DBSCAN obtenha silhueta maior em quatro culturas, ele permanece como contraste: a silhueta isolada não compensa a presença de ruído nem fornece a atribuição completa e os centroides exigidos pela interface.

### 5.2.1 Teste sem as features de escala

A partição principal permanece a das seis colunas. O teste de sensibilidade (`docs/cp4-clustering/results-v6/report.json`, `run_id` `bd276416-cf18-4d68-b931-dd01bcbf9a4a`, ADR 013) reagrupa somente produtividade média, CAGR e CV. O K deixa de ser 2 em soja, café total, arábica e canephora, que passam a 3; milho e cana permanecem em 2. A silhueta cai em cinco culturas: soja de 0,724 para 0,557; milho de 0,708 para 0,394; café total de 0,568 para 0,546; canephora de 0,811 para 0,367; cana de 0,767 para 0,412. Na arábica, a silhueta sobe de 0,490 para 0,560, ainda com K = 3 e um grupo unitário de CAGR extremo. O terceiro grupo da soja, do café total e da arábica é composto por um único município com CAGR extremo: Monte Azul, Carvalhos e São João do Pacuí, respectivamente.

A área, observada apenas depois do ajuste, continua maior na mediana do grupo de maior produtividade: 1.995 ha contra 65 ha na soja e 641 ha contra 7 ha no café total. Não emerge grupo com mediana simultaneamente alta de produtividade e baixa de área. Portanto, a retirada das variáveis absolutas altera K e reduz a separação, mas não revela estrutura alternativa robusta; em três culturas, apenas destaca um outlier de crescimento. Esse resultado refuta H1 dentro do espaço de variáveis da PAM, sem autorizar conclusão sobre zonas agroecológicas não medidas.

## 5.3 Predição no teste 2020–2025

**Achado.** O alvo é a quantidade produzida. Para testar H2 sem confundir candidato supervisionado e baseline, a Tabela 7 apresenta o modelo supervisionado de menor RMSE de validação em 2018–2019 e o compara com a persistência. A persistência apresenta MAE menor nas seis culturas. No artefato operacional, que permite à persistência participar da seleção geral, ela é o `best_model` de milho e canephora.

Figura 7 — Protocolo temporal da predição.

```mermaid
flowchart TD
  alvo["alvo: quantidade_produzida"] --> treino["treino com ano ≤ 2019"]
  treino --> rl["Regressão Linear"]
  treino --> ridge["Ridge"]
  treino --> xgb["XGBoost"]
  treino --> pers["Persistência: baseline separado"]
  treino --> lw["alvo descentrado: exploração"]
  rl --> sel["modelo supervisionado: menor RMSE em 2018–2019 com ajuste ≤ 2017"]
  ridge --> sel
  xgb --> sel
  sel --> teste["teste 2020–2025, lags observados"]
  teste --> comp["comparação com a persistência"]
```

Tabela 7 — Desempenho no teste 2020–2025 (MAE e RMSE em toneladas).

| Cultura | Modelo supervisionado selecionado | MAE do modelo | MAE da persistência | RMSE do modelo | RMSE da persistência | R² pooled | R² within do modelo | R² within da persistência |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Soja | Ridge | 7.016,1 | 4.863,0 | 15.066,4 | 14.024,1 | 0,957 | 0,331 | −0,153 |
| Milho | Ridge | 2.420,0 | 2.193,7 | 9.635,7 | 10.712,1 | 0,882 | −0,081 | −0,683 |
| Café total | Ridge | 906,6 | 868,7 | 2.295,5 | 2.794,7 | 0,858 | −0,521 | −1,498 |
| Café arábica | XGBoost | 938,3 | 918,9 | 2.363,5 | 2.886,3 | 0,856 | −0,123 | −1,500 |
| Café canephora | Regressão linear | 186,4 | 106,8 | 516,1 | 354,1 | 0,805 | −0,273 | −0,030 |
| Cana-de-açúcar | Regressão linear | 14.263,3 | 12.182,3 | 74.526,7 | 73.472,3 | 0,982 | 0,123 | −0,048 |

**Evidência adicional.** Nenhum dos seis modelos supervisionados selecionados vence a persistência em MAE. Um modelo não selecionado, o XGBoost de café total, alcança 860,3 t contra 868,7 t, mas esse resultado de teste não pode substituir a seleção feita na validação. Em RMSE, os modelos selecionados melhoram milho em 10,0%, café total em 17,9% e arábica em 18,1%; soja, canephora e cana pioram. Arábica e canephora só têm features completas de treino em 2017–2019.

**Interpretação.** O R² pooled elevado (0,805 a 0,982) descreve sobretudo diferenças de tamanho entre municípios. O R² within positivo apenas em soja (0,331) e cana (0,123) coexiste com MAE pior que o da persistência. Os resultados não sustentam H2 nem a interpretação de que os modelos supervisionados antecipem a produção anual melhor do que repetir o ano anterior. Hipotetiza-se que a bienalidade do café (Aparecido; Rolim, 2018; Freitas et al., 2024) contribua para o ganho de RMSE sem ganho de MAE nessas culturas; essa leitura é conjectura, pois a bienalidade não foi modelada. Além disso, como o teste é one-step, a conclusão se restringe à previsão anual com histórico observado e não descreve uma trajetória ex ante para 2020–2025.

## 5.4 O que o chat responde

**Achado.** Depois de agrupamento e predição, a consulta estruturada fecha o terceiro eixo do problema de pesquisa. O caminho do número é parser, ferramenta SQL e número citado. Sem chave de API o número ainda sai; com chave, a narrativa só permanece se cada número da frase estiver na ferramenta.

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

O catálogo cobre valor de um ano, série, variação, ranking, comparação, total estadual, participação, cluster, backtest e cobertura. “Café” sem variante é o total. A avaliação interna (v3: 291 rótulos; fidelidade 1,00 nas 40 primeiras perguntas de valor pontual; v4: 297 rótulos com acerto 1,00 de intenção e acordo da ferramenta em 134 consultas) mede acordo com gabarito elaborado pelo próprio autor. O arquivo de frases externas contém 0 frases; portanto, não há avaliação independente. O valor 1,00 descreve somente esse catálogo interno e não deve ser interpretado como acurácia geral do chat. Em conjunto com a seção 4.7, esse resultado sustenta H3 apenas no escopo fechado: o número citado coincide com a ferramenta, mas a generalização permanece aberta.

## 5.5 Hipóteses

Figura 9 — Hipóteses de partida e vereditos medidos.

```mermaid
flowchart TD
  p1["H1: perfis produtivos além da escala"] --> m1["medida: partição principal e sensibilidade"]
  m1 --> r1["não confirmada: escala e outliers dominam"]
  p2["H2: modelo supervisionado melhor que o ano anterior"] --> m2["medida: selecionado na validação vs persistência"]
  m2 --> r2["não confirmada: persistência tem menor MAE"]
  p3["H3: consulta fundamentada na tabela"] --> m3["medida: catálogo fechado"]
  m3 --> r3["parcialmente sustentada: funciona no catálogo; sem avaliação externa"]
```

H1 e H2 não se confirmam neste recorte. Em H1, a partição principal é dominada pela escala, e o teste sem variáveis absolutas produz menor separação ou grupos unitários de crescimento extremo. Em H2, nenhum modelo supervisionado selecionado apresenta MAE inferior ao da persistência. H3 é parcialmente sustentada: a consulta estruturada funciona no catálogo fechado com número citado, mas a generalização a frases não escritas pelo autor permanece não avaliada. Os três vereditos, portanto, decorrem da mesma cadeia de dados, porém de critérios distintos: estrutura do perfil histórico, erro temporal one-step e rastreabilidade do número citado.

## 5.6 Limitações e ameaças à validade

Seleção de K por silhueta in-sample sobre variáveis de cauda pesada favorece partições por escala; o limite de 15% de ruído do DBSCAN é operacional e não passou por análise de sensibilidade. O valor da produção é nominal e não foi deflacionado. Como apenas variáveis PAM entram no agrupamento, os resultados não descrevem zonas agroecológicas.

Na predição, o split temporal é único, a validação usa dois anos e o teste inclui choques como 2020 e a geada de 2021 no café, sem intervalos de confiança por bootstrap. A avaliação principal é one-step, com lags observados durante 2020–2025, e não uma previsão de seis anos feita em 2019. Arábica e canephora têm features completas somente em 2017–2019. O modelo `linear_within` descentraliza o alvo, mas não todas as covariáveis, e por isso não deve ser interpretado como estimador convencional de efeitos fixos.

Na engenharia de dados, a chave municipal por nome e UF admite homônimos e mudanças de toponímia. O extrato contém 1.662 municípios do Sudeste, seis a menos que a malha regional esperada, sem auditoria individual das ausências. Na consulta, os rótulos são do autor e não há frases externas. Transformações logarítmicas, escalonadores robustos, janelas expansivas, bootstrap por município, código IBGE e avaliação externa do chat ficam como trabalhos futuros.

# 6 Conclusão

A plataforma processa a PAM de 1.662 municípios identificados no Sudeste entre 2000 e 2025, totalizando 259.272 linhas. Sobre esse painel comum, agrupamento e predição analisam os 853 municípios de Minas Gerais, e a aplicação integra os resultados à consulta estruturada e ao ramo documental. A cadeia ETL → persistência → features → agrupamento/predição → consulta, descrita no Capítulo 4, é o que torna esses resultados auditáveis.

Quanto aos objetivos específicos, foram entregues o painel auditável, o agrupamento por cultura, a predição com separação temporal e a consulta com números rastreáveis às ferramentas. Quanto às hipóteses: H1 não se confirma porque a partição principal é dominada pela escala e o teste de sensibilidade não revela estrutura alternativa robusta no espaço da PAM; H2 também não se confirma, pois nas seis culturas o modelo supervisionado selecionado por validação apresenta MAE superior ao da persistência no teste one-step; H3 é parcialmente sustentada pela validação funcional interna, mas permanece sem avaliador externo. O R² pooled elevado não altera essa leitura, pois reflete principalmente diferenças de magnitude entre municípios.

A contribuição técnica é a integração de um único contrato de dados aos módulos de perfil histórico, previsão, visualização e consulta. A contribuição metodológica é o protocolo de avaliação: R² pooled alto não demonstra capacidade de acompanhar a variação intra-municipal; o baseline temporal precisa ser confrontado explicitamente com o modelo supervisionado; e o número da consulta estruturada deve ser rastreável à ferramenta, não confiado à geração livre de linguagem. Os limites de generalização são a fonte única, a cobertura desigual, o teste one-step, a ausência de clima e preço e a falta de avaliação externa do chat.

Trabalhos futuros incluem auditar os seis municípios ausentes, adotar chave pelo código IBGE, deflacionar o valor da produção, obter intervalos por bootstrap municipal, ampliar a validação em janela expansiva, avaliar frases externas no chat e explorar transformações logarítmicas ou RobustScaler no agrupamento. Clima e preço permanecem fora deste recorte.

# 7 Referências

APARECIDO, L. E. de O.; ROLIM, G. de S. Forecasting of the annual yield of Arabic coffee using water deficiency. Pesquisa Agropecuária Brasileira, Brasília, v. 53, n. 12, p. 1299-1310, 2018.

BALTAGI, B. H. Econometric analysis of panel data. 6. ed. Cham: Springer, 2021.

BERGMEIR, C.; BENÍTEZ, J. M. On the use of cross-validation for time series predictor evaluation. Information Sciences, v. 191, p. 192-213, 2012.

CALIŃSKI, T.; HARABASZ, J. A dendrite method for cluster analysis. Communications in Statistics, v. 3, n. 1, p. 1-27, 1974.

CERQUEIRA, V.; TORGO, L.; MOZETIČ, I. Evaluating time series forecasting models: an empirical study on performance estimation methods. Machine Learning, v. 109, p. 1997-2028, 2020.

CHEN, T.; GUESTRIN, C. XGBoost: a scalable tree boosting system. In: ACM SIGKDD INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING, 22., 2016, San Francisco. Proceedings [...]. New York: ACM, 2016. p. 785-794.

DAVIES, D. L.; BOULDIN, D. W. A cluster separation measure. IEEE Transactions on Pattern Analysis and Machine Intelligence, v. 1, n. 2, p. 224-227, 1979.

ESTER, M. et al. A density-based algorithm for discovering clusters in large spatial databases with noise. In: INTERNATIONAL CONFERENCE ON KNOWLEDGE DISCOVERY AND DATA MINING, 2., 1996, Portland. Proceedings [...]. Palo Alto: AAAI Press, 1996. p. 226-231.

FREITAS, C. H. de; COELHO, R. D.; COSTA, J. de O.; SENTELHAS, P. C. Smart coffee: machine learning techniques for estimating arabica coffee yield. AgriEngineering, v. 6, n. 4, p. 4925-4942, 2024.

HASTIE, T.; TIBSHIRANI, R.; FRIEDMAN, J. The elements of statistical learning: data mining, inference, and prediction. 2. ed. New York: Springer, 2009.

HYNDMAN, R. J.; ATHANASOPOULOS, G. Forecasting: principles and practice. 3. ed. Melbourne: OTexts, 2021.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. Censo Agropecuário 2017. Rio de Janeiro: IBGE, 2019.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. Produção Agrícola Municipal: tabela SIDRA 5457. Rio de Janeiro: IBGE, 2026. Disponível em: https://sidra.ibge.gov.br/tabela/5457. Acesso em: 10 nov. 2026.

JAIN, A. K. Data clustering: 50 years beyond K-means. Pattern Recognition Letters, v. 31, n. 8, p. 651-666, 2010.

JI, Z. et al. Survey of hallucination in natural language generation. ACM Computing Surveys, v. 55, n. 12, article 248, p. 1-38, 2023.

LEWIS, P. et al. Retrieval-augmented generation for knowledge-intensive NLP tasks. In: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 33., 2020. Proceedings [...]. [S. l.]: Curran Associates, 2020. p. 9459-9474.

MACQUEEN, J. Some methods for classification and analysis of multivariate observations. In: BERKELEY SYMPOSIUM ON MATHEMATICAL STATISTICS AND PROBABILITY, 5., 1967, Berkeley. Proceedings [...]. Berkeley: University of California Press, 1967. p. 281-297.

ROUSSEEUW, P. J. Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, v. 20, p. 53-65, 1987.

VAN KLOMPENBURG, T.; KASSAHUN, A.; CATAL, C. Crop yield prediction using machine learning: a systematic literature review. Computers and Electronics in Agriculture, v. 177, article 105709, 2020.

WILKINSON, M. D. et al. The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data, v. 3, article 160018, 2016.

---

# Apêndice A — Reprodução

A reprodução pressupõe Python 3.12, o arquivo rastreado `data/ibge_pam_raw_dataset.csv`, as dependências de `requirements.txt` e as variáveis de ambiente descritas no projeto. Antes da execução, deve-se registrar o commit com `git rev-parse HEAD`, pois um novo processamento pode gerar outro `run_id`.

Sequência de execução, do dado bruto à interface funcional:

1. `python --version`
2. `python -m pip install -r requirements.txt`
3. `docker compose up -d`
4. `alembic upgrade head`
5. `python -m etl.pipeline`
6. `python -m db.loaders`
7. `python -m ml.features`
8. `python -m ml.clustering`
9. `python -m ml.prediction`
10. `python -m rag.pipeline`
11. `streamlit run app/main.py`

O ETL deve produzir 259.272 linhas, 1.662 municípios identificados e seis culturas no painel do Sudeste. Os números do Capítulo 5 devem ser lidos nos `report.json` arquivados citados no texto; a reexecução pode gerar novo `run_id` e novos artefatos, razão pela qual não substitui os resultados históricos usados no manuscrito.

---

# Parecer de revisão

Material de trabalho. Não entra no corpo exportado. Avalia o estado após a revisão crítica de 10 de novembro de 2026.

Foram corrigidos o significado das sentinelas do SIDRA (com tabela significado/tratamento e nota sobre `X`), a distinção entre o painel do Sudeste e o recorte de Minas Gerais, o alcance de H1, a comparação entre modelos supervisionados e persistência na Tabela 7, a exclusão de `linear_within` de H2, a interpretação one-step da predição e o período das features de agrupamento (2000–2025, ADR 006). A consulta estruturada foi separada conceitualmente do ramo documental de RAG. O título foi enxugado. Foram reforçadas as pontes narrativas entre problema → capítulos → módulos → hipóteses → conclusão, e as limitações passaram a registrar a diferença de seis municípios, o valor nominal, o limite de ruído e a ausência de avaliação externa.

Itens que permanecem fora do texto ou dependem do orientador: data e nomes da folha de aprovação; avaliação externa do chat (0 frases em `docs/cp6-rag/externas/perguntas.txt`); auditoria dos seis municípios; novos experimentos (bootstrap, log/RobustScaler).
