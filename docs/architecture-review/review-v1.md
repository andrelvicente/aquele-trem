# Revisão de arquitetura v1 — Aquele Trem

Diagnóstico somente leitura em 24 de outubro de 2026, no branch `feature/cp6-rag-hybrid-tools` (`eec7fad`). Este arquivo é o norte das sessões de adaptação: um achado por vez, com evidência, rule e skill da camada. Não descreve o desenho ideal. Descreve o que o código faz hoje.

Nota geral: **3,2 / 5** (média simples dos dez eixos). O protocolo de check-in no final é obrigatório antes de editar o projeto.

## 1. Resumo executivo

O projeto está acima de um TCC típico: camadas reais, corte temporal explícito, RAG numérico com SQL em allowlist, CI com PostgreSQL e pgvector, ADRs e resultados versionados. A banca pode questionar a corretude de um reload dos dados, o caminho vetorial do RAG e o protocolo de escolha dos modelos. A ausência de orquestrador ou microserviços não é o problema.

Cinco maiores riscos:

1. Sentinelas IBGE viram `NaN`, e o loader de PAM não atualiza valor já gravado (`on_conflict_do_nothing` mais validação só por contagem).
2. A busca vetorial descarta o filtro de município quando não acha documento, e a resposta não passa por `verify_numbers`.
3. No CP5, o `TimeSeriesSplit` do Ridge corta o painel por posição, `best_model` é o menor RMSE no teste, e o RMSE multi-step não usa o mesmo conjunto do one-step.
4. O dashboard ordena `Cluster.run_id` (UUID). A ferramenta RAG já usa `Cluster.id`.
5. Reprodutibilidade do zero: dependências só com `>=` e sem lockfile; o quickstart sobe o Streamlit sem migração nem carga; testes de banco somem em skip se o Postgres não está no ar.

## 2. Mapa da arquitetura atual

`etl/` não importa `db/` nem `poc/`. A UI não importa os pipelines de `ml/`. O ciclo real é `rag/tools/producao.py` importando um símbolo privado de `app/`.

```mermaid
flowchart TD
  csv[ibge_pam_raw_dataset.csv]
  etl[etl]
  parquet[pam_sudeste.parquet]
  loaders[db.loaders]
  pg[(PostgreSQL)]
  features[ml.features]
  clustering[ml.clustering]
  prediction[ml.prediction]
  rag[rag]
  app[app_Streamlit]
  csv --> etl --> parquet --> loaders --> pg
  pg --> features --> pg
  pg --> clustering --> pg
  pg --> prediction --> pg
  pg --> rag
  rag --> pg
  app --> rag
  app --> pg
  rag -->|"_PRODUCAO_COLUMNS"| app
```

## 3. Scorecard

| Eixo | Nota | Evidência-chave | Risco |
|------|------|-----------------|-------|
| Estrutura e modularização | 4 | `etl/` isolado de `db/` e de `poc/`; ciclo em `rag/tools/producao.py:12` | médio |
| Design e padrões | 3 | Features e sentinelas são funções puras; páginas abrem sessão; Pydantic só no RAG | médio |
| Dados e persistência | 3 | Uniques, FKs e `downgrade()` nas quatro migrações; reload não atualiza medida | alto |
| ML | 3 | Corte 2019/2020 testado; Ridge, `best_model` e multi-step não sustentam a frase do relatório | alto |
| RAG | 3 | Allowlist e `verify_numbers` no caminho de ferramenta; o vetorial escapa | alto |
| Streamlit | 3 | `cache_resource` e `cache_data` corretos; sem `ttl`, exceção crua no chat | médio |
| Qualidade e CI | 3 | CI com ruff, mypy, Alembic e pytest; sem cobertura e sem lock; mypy não estrito | médio |
| Configuração e operação | 3 | `.env` fora do git; compose com healthcheck; senha default e URL sem `quote_plus` | médio |
| Documentação científica | 4 | ADRs 001–008 e `results-v*` preservados; status de CP e contagem de features divergem | médio |
| Manutenibilidade | 3 | Nenhum `TODO` em Python; `intent.py` (547), `producao.py` (523), `golden.py` (642) | baixo |

## 4. Comandos executados

Resultados desta sessão. Nenhuma porcentagem de cobertura foi inventada.

| Comando | Resultado |
|---------|-----------|
| `ruff check .` | Passou |
| `ruff format --check .` | Falhou em `.cursor/skills/ibge-sidra-etl/SKILL.md` (alinhamento de um bloco Python). O CI roda o mesmo comando |
| `mypy etl db ml rag app tests` | Sucesso, 139 arquivos. Configuração sem `strict` (`pyproject.toml` linhas 53–59, `ignore_missing_imports = true`) |
| `pytest -q --maxfail=5` | 168 passed, 28 skipped, 1 warning (`google.generativeai` via LlamaIndex). Os 28 skips são PostgreSQL indisponível |
| `pytest-cov` | Não instalado (`ModuleNotFoundError`). O upload de `htmlcov/` no CI é no-op |

Os testes de banco não foram repetidos com o Postgres local: `tests/db_support.py:85` faz `TRUNCATE` das tabelas analíticas no `DATABASE_URL` configurado.

## 5. Achados detalhados

Status inicial de todos: **aberto**, salvo onde a etapa de produtividade desta mesma entrega já corrigiu o texto da rule. Nenhum achado de código de aplicação foi implementado aqui.

### ARQ-001 — sentinela ausente vira NaN

- Eixo: dados. Severidade: alta. Tipo: bug de corretude. Esforço: P. Risco da mudança: baixo.
- Evidência: `etl/transformers/sentinels.py:19-20` devolve `float("nan")` quando o mapa vale `None`. `db/loaders/pam.py:74-84` copia o float para `NUMERIC`.
- Problema: no PostgreSQL, `NaN` numérico não é `NULL`. `IS NULL` não o encontra, e `SUM`/`AVG` contaminam. Hipótese de runtime: o `INSERT` não foi executado nesta revisão; o caminho no código está confirmado.
- Recomendação: `None` quando `pd.isna`, com teste de loader. Princípio: dado ausente é `NULL`, não um valor de ponto flutuante. Prática: contrato de dados explícito.
- Estado: fechado. `tests/etl/test_sentinels.py` espera `None`; `tests/db/test_loaders.py` relê a célula com `IS NULL`.

### ARQ-002 — reload não atualiza a medida

- Eixo: dados. Severidade: alta. Tipo: bug de corretude. Esforço: P. Risco da mudança: médio, porque a segunda carga passa a gravar o valor novo.
- Evidência: `db/loaders/pam.py:102` usa `on_conflict_do_nothing`. `db/loaders/pam.py:123-131` só confere 6 culturas, 1.662 municípios e 259.272 linhas.
- Problema: um Parquet corrigido com a mesma cardinalidade passa na validação e deixa o valor antigo. Loaders de ML e RAG já usam `do_update`. A rule `database-patterns.mdc` já pedia atualização; o loader não seguia.
- Recomendação: `on_conflict_do_update` nas cinco medidas e em `nome_display`, mais um teste que altera uma célula e relê. Princípio: carga idempotente de verdade (upsert), não só ausência de duplicata.
- Estado: fechado. `tests/db/test_loaders.py` altera a quantidade e relê 99 sem duplicar a linha.

### ARQ-003 — filtro vetorial é abandonado

- Eixo: RAG. Severidade: alta. Tipo: risco de alucinação. Esforço: P. Risco da mudança: baixo. Mais recusas é o comportamento desejado.
- Evidência: `rag/query/retriever.py:192-216` tenta município e cultura, depois só município, só cultura e por fim o corpus inteiro. `rag/query/engine.py:236-258` devolve `str(response)` sem `verify_numbers`. O caminho de ferramenta verifica em `rag/query/engine.py:203-218`.
- Problema: uma pergunta sobre um município pode citar números de outro. A garantia do ADR 007 vale só para a ferramenta SQL.
- Recomendação: se a pergunta resolveu município, não buscar o corpus inteiro; recusar ou mostrar só o texto que passou no mesmo verificador. Princípio: grounding e citação no mesmo caminho que produz a resposta.
- Estado: fechado. `tests/rag/test_retriever.py` não devolve documento de outra cidade; `tests/rag/test_verify.py` rejeita número novo.

### ARQ-004 — exceção crua no chat

- Eixo: aplicação e segurança. Severidade: alta. Tipo: risco. Esforço: P. Risco da mudança: baixo.
- Evidência: `app/pages/4_Chat_RAG.py:167-170` grava `f"Erro ao processar a pergunta: {exc}"`. As páginas 1–3 não capturam falha de banco.
- Problema: mensagem de SQLAlchemy pode incluir a URL. Hipótese: a senha nem sempre aparece; o código não filtra nada. Confirmado que a exceção vai para a tela.
- Recomendação: frase fixa em português e `logger.exception`. Princípio: o cliente não é canal de diagnóstico.
- Estado: fechado. `tests/app/test_errors.py` mostra que a frase fixa não contém a exceção.

### ARQ-005 — RidgeCV não é um split temporal

- Eixo: ML. Severidade: alta. Tipo: risco para a defesa. Esforço: M. Risco da mudança: médio se o pipeline for reexecutado. Não reexecutar sem arquivar `results-v5` e sem ADR.
- Evidência: `ml/prediction/features.py:38` ordena por município, cultura e ano. `ml/prediction/model.py:179-183` aplica `TimeSeriesSplit` nessa ordem.
- Problema: um fold pode treinar em 2019 do município A e validar em 2005 do município B. O teste 2020–2025 não entra nesse CV. O alpha escolhido não é temporalmente honesto. Os rótulos de teste continuam fora do `fit`.
- Recomendação: ordenar a matriz de treino por `ano`, ou usar janela expansiva por ano, com teste em que todo ano de validação é posterior ao treino do fold. Princípio: validação respeita a seta do tempo em painel, não a posição da linha.
- Estado: fechado. `tests/ml/prediction/test_year_split.py` exige que o menor ano de validação do fold seja posterior ao maior ano de treino, com 2019 nas primeiras linhas.

### ARQ-006 — best_model é escolhido no teste

- Eixo: ML. Severidade: média. Tipo: risco para a defesa. Esforço: P. Risco da mudança: médio se o rótulo arquivado for reescrito; baixo se o campo for só renomeado.
- Evidência: `ml/prediction/report.py:17-26` escolhe o menor RMSE entre as métricas de teste. O grid do XGBoost usa 2018–2019 em `ml/prediction/model.py:86-90`.
- Problema: o rótulo "melhor modelo" e os gráficos desse vencedor são escolha no conjunto de teste. A tabela completa permanece em `report.json`.
- Recomendação: escolher na fatia 2018–2019, ou renomear para `lowest_test_rmse_model`. Princípio: o conjunto de teste não escolhe o modelo.
- Estado: fechado. `tests/ml/prediction/test_model_selection.py` dá o menor RMSE de teste a um modelo e exige que vença o de menor `rmse_validacao`. O `results-v5` não foi reescrito. ADR 011.

### ARQ-007 — RMSE multi-step não é o mesmo experimento

- Eixo: ML. Severidade: alta. Tipo: risco para a defesa. Esforço: M. Risco da mudança: médio se reexecutar. Arquivar antes.
- Evidência: `ml/prediction/multistep.py:99-105` lê PAM observado, inclusive rendimento. `ml/prediction/multistep.py:185-190` compara a cadeia com o histórico real e substitui só a produção prevista. Em `docs/cp5-prediction/results-v5/report.json`, soja tem 1.373 linhas no teste pontuado, 1.525 no diagnóstico e 1.403 no encadeado (`rmse_degradation_ratio` 1,20). Café total tem razão 0,94 com 3.103 linhas encadeadas contra 3.040 pontuadas.
- Problema: a razão não mede "quanto a cadeia degrada". Rendimento observado devolve produção passada para um forecast que afirma ter esquecido essa produção. O próprio JSON avisa que área e rendimento usam o ano anterior observado.
- Recomendação: inner join com o índice one-step antes das duas RMSEs. Documentar que a cadeia não é fechada enquanto `rendimento_medio_lag_1` for observado. Princípio: métricas comparadas saem da mesma amostra.
- Estado: fechado. `tests/ml/prediction/test_multistep.py` descarta a linha encadeada fora do one-step e mostra que o rendimento observado de 2020 não muda a previsão encadeada de 2021. ADR 011.

### ARQ-008 — execução de clustering ordenada por UUID

- Eixo: aplicação. Severidade: média. Tipo: bug. Esforço: P. Risco da mudança: baixo.
- Evidência: `app/queries/clusters.py:30-35` ordena `desc(Cluster.run_id)`. `rag/tools/clusters.py:15-22` usa `Cluster.id.desc()` e o comentário explica o motivo.
- Problema: UUID4 não é cronológico. Com duas execuções, o mapa pode mostrar a que ordena lexicograficamente, não a última. Hipótese se o banco tiver um único `run_id` por cultura: o bug fica latente.
- Recomendação: `max(Cluster.id)` e um teste com dois UUID fora de ordem lexicográfica. Princípio: ordem de inserção é o surrogado; UUID é identidade.
- Estado: fechado. `tests/app/test_clusters.py` insere o UUID lexicograficamente maior primeiro e a query devolve o maior `id`.

### ARQ-009 — rag importa símbolo privado de app

- Eixo: estrutura. Severidade: média. Tipo: acoplamento. Esforço: P. Risco da mudança: baixo.
- Evidência: `rag/tools/producao.py:12` faz `from app.queries.producao import _PRODUCAO_COLUMNS`.
- Problema: a direção fica `app → rag → app`. A ferramenta depende do pacote de UI.
- Recomendação: mover o mapa de colunas para `rag/tools` ou `db` e importar dos dois lados. Princípio: dependências apontam para dentro (UI depende de domínio, não o contrário).
- Estado: fechado. `tests/rag/test_imports.py` percorre `rag/` e não encontra import de `app`.

### ARQ-010 — ids de café são mágicos

- Eixo: ML. Severidade: média. Tipo: bug latente. Esforço: P. Risco da mudança: baixo.
- Evidência: `ml/prediction/diagnostics.py:14-19` fixa café nos ids 2, 3 e 4. `docs/cp5-prediction/results-v5/report.json` está consistente (soja=1, café=2). `db/constants.py:9-16` semeia café primeiro. v2 e v4 tinham soja=7.
- Problema: um banco novo pela ordem atual do seed receberia café=1 e o diagnóstico trocaria os rótulos. O id não é contrato. O relatório v5 não está errado.
- Recomendação: resolver pelo slug no frame. Princípio: chave natural estável, não surrogate de uma carga antiga.
- Estado: fechado. `tests/ml/prediction/test_diagnostics.py` usa ids 10, 11 e 12 e exige as seções `cafe`, `cafe_arabica` e `cafe_canephora`.

### ARQ-011 — slugs de cultura duplicados

- Eixo: dados. Severidade: média. Tipo: risco de deriva. Esforço: P. Risco da mudança: baixo.
- Evidência: `etl/constants.py:27-34` e `db/constants.py:9-16` listam os mesmos seis slugs em estruturas invertidas. Nenhum teste compara os conjuntos.
- Problema: um slug só de um lado falha tarde, no loader, quando o Parquet de teste existe.
- Recomendação: uma tupla compartilhada ou um teste de igualdade de conjuntos. Princípio: uma fonte de verdade para o contrato.
- Estado: fechado. `tests/etl/test_crop_slugs.py` exige o mesmo conjunto de slugs em `TARGET_CROPS` e `CULTURA_SEED`.

### ARQ-012 — o teste de forward-fill não exercita o fill

- Eixo: ML. Severidade: média. Tipo: teste que não trava a regressão. Esforço: P. Risco da mudança: baixo.
- Evidência: `tests/ml/prediction/test_features.py` espera `area_plantada_lag_1 == 130` em 2006, e 2005 já vale 130 no fixture. O `ffill` em `ml/prediction/features.py:46-48` está correto (só o passado, ADR 005).
- Problema: apagar o `ffill` ainda deixa o teste verde.
- Recomendação: 2005 nulo, 2003 igual a 120, e o lag em 2006 igual a 120. Caso espelho: valor só no futuro não preenche o passado.
- Estado: fechado. `tests/ml/prediction/test_features.py` deixa 2005 nulo, exige lag 120 em 2005 e em 2006, e o 140 de 2006 não volta para o passado.

### ARQ-013 — K e silhouette na mesma matriz

- Eixo: ML. Severidade: média. Tipo: limitação metodológica, não vazamento para o CP5. Esforço: P para documentar, G para reexecutar com holdout. Risco da mudança: alto se o k mudar.
- Evidência: `ml/clustering/model.py:60-77` escolhe k pelo silhouette da matriz que depois reporta. `ml/clustering/preprocess.py` faz `fit` do scaler na amostra inteira. CP5 não lê `features_ml`.
- Problema: a qualidade do cluster é otimista. Para a defesa, o clustering é descritivo. v1–v3 escolheram k=2.
- Recomendação: manter o fit descritivo e escrever a limitação. Não impor holdout antes da banca. Princípio: métrica de seleção e métrica reportada não são a mesma coisa; quando forem, dizer isso.
- Estado: fechado como limitação escrita. `docs/cp4-clustering/analysis-v3.md` registra que k e Silhouette saem da mesma matriz e que o k não foi reescolhido.

### ARQ-014 — a UI usa o usuário que escreve

- Eixo: RAG e segurança. Severidade: média. Tipo: ausência de fronteira de privilégio, não injection no chat. Esforço: M. Risco da mudança: médio.
- Evidência: `db/session.py` dá commit. `db/config.py:34-39` default `postgres`/`postgres`. Não há `GRANT` nem role somente leitura. `rag/query/retriever.py:134-148` interpola só cláusulas fixas; pergunta e vetor são binds. `rag/eval/golden.py:72-78` interpola cidade e slug, só no avaliador.
- Problema: um defeito na UI pode escrever em qualquer tabela. Não há text-to-SQL no chat.
- Recomendação: role com `SELECT` nas tabelas analíticas e `INSERT`/`UPDATE` só em `rag_query_log`. Logar também recusa e resposta vetorial, e passar o texto vetorial em `verify_numbers`. Princípio: menor privilégio. A role fica estrutural; o log e o verificador cabem antes.
- Estado: fechado. `tests/db/test_app_role.py` mostra que `aquele_trem_app` lê `producao_agricola` e não insere. `tests/db/test_config.py` exige `quote_plus` na senha. O log e o verificador já estavam fechados em ARQ-003 e ARQ-004.

### ARQ-015 — dependências sem lock

- Eixo: configuração. Severidade: média. Tipo: reprodutibilidade. Esforço: M. Risco da mudança: baixo no lock; baixo ao remover o pacote de vector store, que não é importado.
- Evidência: `pyproject.toml:11-32` só tem limites `>=`. Não há `uv.lock` nem `poetry.lock`. Busca em `*.py`: nenhum `import polars` e nenhum `vector_stores`. A busca vetorial é SQL direto.
- Problema: o DoD do CP9 pede versões reprodutíveis. Polars está na stack declarada e não é usado: documentar, não remover nesta fase.
- Recomendação: lockfile e CI instalando do lock. `llama-index-vector-stores-postgres` pode sair se o import continuar ausente. Princípio: build reproduzível (12-factor e supply chain).
- Estado: fechado. `requirements.txt` é o lock do pip-tools. O CI instala esse arquivo. O pacote de vector store saiu do `pyproject.toml`. Polars permanece declarado.

### ARQ-016 — status de checkpoint diverge

- Eixo: documentação. Severidade: média. Tipo: deriva de docs. Esforço: P. Risco da mudança: baixo.
- Evidência: `.cursor/rules/project-context.mdc` dizia CP2–CP9 pendentes. README e `AGENTS.md` marcam CP2–CP6 e CP8 concluídos, CP9 aberto. `docs/index.md` não lista CP8 nem CP9 e não linka CP6 no índice de seções. README linhas 133–146 e `make setup` não rodam `alembic upgrade head` nem os loaders. `.env.example` fixa a porta 5432 dentro de `DATABASE_URL`; mudar só `POSTGRES_PORT` desloca o container e deixa a app na porta antiga.
- Problema: o agente always-apply e o quickstart levam a um sistema vazio ou a um checkpoint errado.
- Recomendação: um bloco "do zero" (compose, migração, ETL, loaders, Streamlit) e `DATABASE_URL` alinhado a `POSTGRES_PORT`. A rule de contexto é atualizada nesta entrega. README, Makefile e `docs/index.md` ficam no PR `feature/cp9-repro-docs`.
- Estado: fechado. O README sobe compose, `alembic upgrade head`, ETL, loaders e Streamlit. `.env.example` deixa a URL sair de `POSTGRES_PORT`. `docs/index.md` lista CP6, CP8 e CP9.

### ARQ-017 — ADR 004 conta 12 features; o vetor tem 11

- Eixo: documentação. Severidade: baixa. Tipo: deriva de docs. Esforço: P. Risco da mudança: baixo.
- Evidência: `docs/decisions/004-v3-exogenous-features.md` linhas 30 e 36. `ml/prediction/constants.py:54-76`: 3 lags, 2 médias móveis, `ano`, `delta_pct`, 3 lags PAM, `mun_baseline`.
- Problema: um slide de "12 features" não corresponde à matriz. Não falta coluna no código.
- Recomendação: corrigir o ADR e a análise que repetir 12. Princípio: o texto da defesa cita o vetor que o código treina.
- Estado: fechado. O ADR 004 e `docs/cp5-prediction/analysis-v3.md` contam 11 features, as de `ml/prediction/constants.py`.

### ARQ-018 — o CSV bruto está no git

- Eixo: operação. Severidade: baixa. Tipo: texto que contradiz o repositório. Esforço: P. Risco da mudança: baixo. Não remover o arquivo.
- Evidência: `.gitignore:51` desfaz o ignore de `data/ibge_pam_raw_dataset.csv`. `AGENTS.md` chamava o arquivo de gitignored.
- Problema: o pipeline do zero depende desse CSV. Dizer que ele não está no git faz o próximo agente apagá-lo do índice.
- Recomendação: declarar a exceção. O Parquet em `data/processed/` continua de fora.
- Estado: fechado. O README declara o CSV versionado como exceção de `data/`.

### ARQ-019 — estimador não é persistido

- Eixo: ML. Severidade: baixa. Tipo: limitação. Esforço: G. Risco da mudança: médio.
- Evidência: não há `joblib` nem `pickle` em `ml/`. `run_id = uuid.uuid4()` em `ml/clustering/loader.py` e `ml/prediction/loader.py`.
- Problema: um ano novo exige refit, e o refit do scaler move todos os municípios. UUID não ordena no tempo (ver ARQ-008).
- Recomendação: não introduzir plataforma de tracking. Se persistir, gravar o estimador ao lado do `report.json` sob o mesmo `run_id`. Princípio: artefato reprodutível sem serviço novo.
- Estado: fechado. `tests/ml/test_artifacts.py` confere o sha256 de `estimator.joblib`. O relatório da execução grava esse hash. O binário fica de fora do git.

### ARQ-020 — a rule de ETL descrevia outro pipeline

- Eixo: regras. Severidade: baixa. Tipo: instrução que induz o agente ao desenho antigo. Esforço: P. Risco da mudança: baixo.
- Evidência: a rule falava em tabelas 1612/1613, filtro por código IBGE `31` e `data/raw/`. O código é SIDRA 5457, Sudeste por regex `Nome (UF)`, Parquet em `data/processed/`.
- Problema: a próxima sessão "corrige" o ETL para um desenho que o projeto abandonou.
- Recomendação: a rule descreve o fluxo real e a sentinela alvo (`None`). Estado atual do código de sentinela continua ARQ-001.
- Estado: fechado nesta entrega, só na rule `etl-patterns.mdc`. O código de `sentinels.py` permanece aberto em ARQ-001.

### ARQ-021 — município sem código IBGE

- Eixo: dados. Severidade: baixa. Tipo: hipótese de cobertura. Esforço: G. Risco da mudança: médio.
- Evidência: `db/models/municipio.py` usa `UNIQUE (nome, estado)`. A contagem travada é 1.662. A malha atual do Sudeste soma 1.668. A causa dos seis nomes não foi auditada nesta leitura.
- Problema: homônimos entre UFs dependem do texto do nome. Não há como auditar ausência contra o código oficial sem uma coluna que o extrato talvez nem tenha.
- Recomendação: persistir o código só se o CSV 5457 já o trouxer. Não integrar outra fonte. Registrar a limitação na defesa.
- Estado: fechado como limitação escrita. A primeira coluna do extrato é `Brasil, Grande Região e Município`; não há código. A identidade fica no par nome e UF, em `docs/cp4-clustering/analysis-v3.md` e no README.

### ARQ-022 — cache sem validade e mapa reconstruído

- Eixo: aplicação. Severidade: baixa. Tipo: performance e dado velho na tela. Esforço: P. Risco da mudança: baixo.
- Evidência: `@st.cache_data` nas páginas e em `app/geo.py` não declara `ttl`. `app/pages/1_Dashboard.py:141-150` junta o GeoJSON e monta o Folium a cada rerun. Os tiles são OpenStreetMap; o dado analítico continua só PAM.
- Problema: depois de uma nova execução de clustering, a UI mostra o frame antigo até o processo reiniciar. O mapa repete trabalho a cada expander.
- Recomendação: `ttl` nos frames e cache do GeoJSON enriquecido por `(cultura, algoritmo, run_id)`. Hipótese: o mapa fica em branco offline.
- Estado: fechado. `tests/app/test_geo_cache.py` exige `ttl` e a chave `(cultura, algoritmo, run_id)`. Os frames das páginas usam `FRAME_CACHE_TTL`.

### ARQ-023 — convenção de commit incompleta no histórico

- Eixo: qualidade. Severidade: baixa. Tipo: preferência de processo, não bug. Esforço: P. Risco da mudança: baixo.
- Evidência: `53f0877` é `fix:` sem escopo. `bc63821` é `feat(query)`, escopo fora da lista. `.github/workflows/pr-title.yml` aceita o tipo `refact`, não `refactor`.
- Problema: um título `refactor` é recusado pelo check, e o histórico mistura os dois.
- Recomendação: documentar `refact` como o tipo do repositório, ou alinhar o workflow a `refactor`. Não reescrever commits já publicados.
- Estado: aberto.

## 6. O que já está bom

1. O corte de treino e teste é um predicado de ano, sem `train_test_split` e sem shuffle. `mun_baseline` sai da média do treino. O CP5 não junta `features_ml`.
2. Pergunta numérica não vira SQL livre. O parser, `TOOL_BY_INTENT` e `verify_numbers` descartam narrativa com número ou município novo (`rag/query/engine.py:203-218`).
3. `etl/` e `db/` não se importam e não importam `poc/`. O CSV é lido com `dtype=str` e `keep_default_na=False`, então `"-"` chega como texto ao transformador.
4. As quatro migrações têm `downgrade()`. Há índice HNSW de cosseno e GIN em `conteudo_tsv`. As fatos têm chave natural única.
5. O CI roda ruff, mypy, `alembic upgrade head` e pytest contra pgvector com healthcheck (`.github/workflows/ci.yml`).
6. Os pipelines gravam em `data/processed/`. Nenhum módulo em `ml/` escreve em `docs/**/results-v*`.
7. `RANDOM_STATE = 42` está em `ml/constants.py` e tem teste. Não há `print` em `etl/`, `db/`, `ml/` nem `app/`. O único `print` de produção fora de `poc/` é `rag/eval/__main__.py:352`.
8. `.env` não está no índice. Chaves de LLM saem do ambiente (`rag/config.py`).

## 7. Limitações para a defesa

- Clustering descritivo: k e silhouette na mesma amostra; v1–v3 escolheram k=2. O estimador não é persistido.
- R² pooled alto convive com sinal de escala (`ano`, `mun_baseline`). O ADR 004 já diz isso. O multi-step não é um forecast fechado: rendimento e área observados entram na cadeia, e a razão usa amostras diferentes.
- Identidade municipal por nome, sem código IBGE. O banco guarda o Sudeste; o foco analítico é Minas Gerais. A contagem travada é 1.662 municípios.
- Números do chat são confiáveis no caminho de ferramenta. Glossário e perguntas de perfil podem citar outro município se o filtro relaxar (ARQ-003).
- Não há clima, preço nem outra fonte. É limite de escopo.
- Dependências não estão pinadas. Reproduzir o ambiente da banca exige o venv atual ou um lock ainda inexistente.
- O golden set mede parser e ferramenta. Não mede se o documento certo (a `chave`) veio no top-5.
- Café arábica e canephora têm histórico curto. O diagnóstico que os separa resolve o slug no frame.

## 8. Backlog priorizado

Ordem dentro de cada grupo: impacto dividido pelo esforço. Status `aberto` espera a sua escolha. A implementação de código não faz parte desta revisão.

### Quick wins (menos de 2 h cada)

| ID | Item | Status |
|----|------|--------|
| ARQ-001 | `NaN` → `None` no loader, com teste | fechado |
| ARQ-004 | Mensagem de erro fixa no chat | fechado |
| ARQ-008 | Ordenar execução de cluster por `id`, com teste | fechado |
| ARQ-003 | Não relaxar filtro quando o município foi resolvido | fechado |
| ARQ-009 | Quebrar o import `rag` → `app` | fechado |
| ARQ-010 | Diagnóstico de café pelo slug | fechado |
| ARQ-012 | Fixture de `ffill` que falha se o fill sumir | fechado |
| ARQ-011 | Teste de igualdade dos slugs ETL e DB | fechado |
| ARQ-016 | README, `docs/index.md` e quickstart. A rule de contexto já foi alinhada | fechado |
| ARQ-017 | ADR 004 com 11 features | fechado |
| ARQ-018 | Texto do README sobre o CSV. A exceção já está na rule e em `AGENTS.md` | fechado |
| ARQ-015 | Remover `llama-index-vector-stores-postgres` se o import continuar ausente | fechado |
| ARQ-022 | `ttl` no cache e GeoJSON cacheado por execução | fechado |
| ARQ-020 | Rule de ETL | fechado (só a rule) |

### Estruturais (1 a 2 dias)

Sem reexecutar ML, salvo pedido explícito. Se reexecutar, copiar o `results-v*` atual antes.

| ID | Item | Status |
|----|------|--------|
| ARQ-002 | `on_conflict_do_update` das medidas e de `nome_display` | fechado |
| ARQ-005 | CV do Ridge por ano, com ADR | fechado |
| ARQ-006 | Rótulo de modelo escolhido fora do teste, com ADR | fechado |
| ARQ-007 | RMSEs do multi-step na mesma amostra | fechado |
| ARQ-014 | Role `aquele_trem_app` com leitura analítica e escrita só em `rag_query_log` | fechado |
| Lockfile | `uv lock` ou pip-tools, e o CI instala do lock | fechado |

### Opcionais / pós-TCC

- ruff `B` e pre-commit.
- mypy estrito e `pytest-cov`: fechados. `strict = true` em `pyproject.toml`. O CI falha abaixo de 65, um ponto abaixo dos 66% medidos em `etl`, `db`, `ml`, `rag` e `app`.
- O extrato SIDRA 5457 não tem código de município. A limitação está em `docs/cp4-clustering/analysis-v3.md`. Não acrescentar coluna nem outra fonte.
- O estimador da execução fica em `estimator.joblib`, com o sha256 no `report.json`. O binário não entra no git.
- Testes de `app/queries` sem browser, e hit@5 por `chave` no golden set.
- Fatiar `rag/query/intent.py` e `rag/tools/producao.py` sem mudar comportamento.
- Coluna `created_at` em `clusters` no lugar de inferir ordem pelo `id`.
- Alinhar o tipo `refact` do workflow com o histórico (ARQ-023).

## 9. Plano de execução em PRs

Um tema por branch `feature/cp9-...`. Teste junto da mudança. Ao fim: `ruff check .`, `ruff format --check .`, `mypy` e `pytest -q`. Não commitar sem pedido. Não reexecutar clustering nem predição nestes PRs.

| Branch | Commit | Aceite | Testes |
|--------|--------|--------|--------|
| `feature/cp9-pam-nulls` | `fix(db): persist IBGE missing sentinels as NULL` | Célula `".."` relida como `NULL`; contagens atuais preservadas | Loader com uma célula sentinela e `IS NULL` |
| `feature/cp9-pam-upsert` | `fix(db): refresh PAM measures on reload` | Segunda carga com valor alterado grava o número novo | Idempotência de contagem e assert do valor |
| `feature/cp9-cluster-run-order` | `fix(app): select latest clustering run by row id` | Dois UUIDs fora de ordem lexicográfica; a query devolve o maior `id` | Teste de `app/queries/clusters.py` |
| `feature/cp9-rag-grounding` | `fix(rag): keep entity filters and verify vector answers` e `fix(app): hide raw chat exceptions` e `refact(rag): stop importing UI column map` | Município resolvido não cai no corpus inteiro; número novo na narrativa vetorial é rejeitado; a string mostrada ao usuário não contém a exceção | Retriever, `verify_numbers`, import sem `app` |
| `feature/cp9-ml-eval-protocol` | `fix(ml): make Ridge CV year-ordered` e `fix(ml): select reported model on the validation window` | Todo ano de validação do fold é posterior ao treino; `best_model` não lê o RMSE de 2020–2025 | Teste do splitter e do seletor. ADR 011. Sem reexecução |
| `feature/cp9-multistep-alignment` | `fix(ml): score chained forecast on the one-step row set` | A razão usa só a interseção das duas amostras | Teste com dois conjuntos diferentes |
| `feature/cp9-repro-docs` | `docs: align checkpoint status, quickstart and feature count` | Índice, README (compose, `alembic upgrade head`, ETL, loaders, Streamlit; `DATABASE_URL` e `POSTGRES_PORT` juntos), ADR 004 com 11 features, CSV versionado declarado | Releitura dos três arquivos. Rules ficam de fora |
| `feature/cp9-agent-practices` | `docs: add guardrail rules and skills from the architecture review` | Rules, skills e índice em `AGENTS.md` como na seção 11 | `ruff format --check` nos SKILL.md |
| `feature/cp9-lockfile` | `chore: pin dependencies with a lockfile` | CI instala do lock. Polars permanece declarado. O pacote LlamaIndex de vector store sai só se continuar sem import | Install do lock no CI |

O PR `feature/cp9-agent-practices` é o que esta entrega prepara em `.cursor/` e em `AGENTS.md`. O código de `etl/`, `db/`, `ml/`, `rag/` e `app/` espera a escolha dos IDs.

## 10. ADRs a criar depois, não agora

- `docs/decisions/009-pam-nulls-and-upsert.md` — sentinela ausente é `NULL`; recarga atualiza medida.
- `docs/decisions/010-cluster-run-order.md` — execução vigente é a de maior `id`, não a de maior UUID.
- `docs/decisions/011-prediction-selection-protocol.md` — só com ARQ-005 e ARQ-006: CV por ano e modelo reportado escolhido fora do teste.
- `docs/decisions/012-vector-answers-stay-filtered.md` — filtro de entidade resolvida não é relaxado; número vetorial passa pelo mesmo verificador.

## 11. Guia para agentes

Abrir a skill da camada antes do diff. A rule `architecture-north.mdc` só aponta para este arquivo.

| Camada | Rule | Skill |
|--------|------|-------|
| Qualquer adaptação | `.cursor/rules/architecture-north.mdc` | `.cursor/skills/architecture-checkin/SKILL.md` |
| ETL e sentinelas | `.cursor/rules/etl-patterns.mdc` | `.cursor/skills/ibge-sidra-etl/SKILL.md`, `.cursor/skills/data-loading/SKILL.md` |
| Banco e migração | `.cursor/rules/database-patterns.mdc` | `.cursor/skills/data-loading/SKILL.md` |
| Clustering e predição | `.cursor/rules/ml-patterns.mdc` | `.cursor/skills/ml-evaluation/SKILL.md`, `.cursor/skills/research-docs/SKILL.md` |
| RAG | `.cursor/rules/rag-patterns.mdc` | `.cursor/skills/rag-guardrails/SKILL.md` |
| Streamlit | `.cursor/rules/app-patterns.mdc` | `.cursor/skills/rag-guardrails/SKILL.md` no chat |
| Checkpoint | `.cursor/rules/project-context.mdc` | `.cursor/skills/checkpoint-guide/SKILL.md` |

`frontend-standards.mdc` aponta para `frontend/**/*.{ts,tsx}`. Esse diretório não existe. A UI é Streamlit e segue `app-patterns.mdc`.

Onde a rule diz `Estado atual: ARQ-xxx`, o código ainda viola a prática. Não tratar o achado como corrigido.

## 12. Protocolo de check-in

Cada sessão de adaptação começa e termina por estes bullets. "Perfeito" significa o scorecard subindo com evidência, um achado por vez. Não é reescrita da plataforma.

### Check-in de sessão

- Ler o resumo executivo, o scorecard e o backlog ainda aberto neste arquivo.
- Abrir a rule da camada (`etl-patterns`, `database-patterns`, `ml-patterns`, `rag-patterns`, `app-patterns` ou `python-standards`) e a skill da camada (`data-loading`, `ml-evaluation`, `rag-guardrails`, `ibge-sidra-etl` ou `research-docs`) antes de propor diff.
- Escolher um único item: o de maior impacto dividido pelo esforço que ainda esteja aberto. Não antecipar o PR seguinte.
- Declarar no começo da resposta o ID (`ARQ-0xx`), a branch `feature/cp9-...`, o commit Conventional e o critério de aceite da seção 9.
- Recusar clima, NASA, API externa de dados, evolução de `poc/`, overwrite de `docs/**/results-v*/` e commit de CSV, Parquet ou `data/`. O CSV `data/ibge_pam_raw_dataset.csv` já versionado permanece.
- Se o item mudar fórmula, threshold ou protocolo de avaliação, o mesmo PR cria o ADR. Se reexecutar pipeline, arquivar a versão atual antes.

### Check-in antes do diff

- Escrever ou ajustar o teste que demonstra o achado antes de mudar o comportamento. Sem rede de segurança, sem refatoração.
- Manter I/O (sessão, arquivo, Streamlit) fora da função que contém a regra de negócio.
- Se a prática nova não cabe na rule ou na skill da camada, atualizar esse arquivo no mesmo PR, com a linha `Estado atual` apontando para o ARQ enquanto o código não cumprir.
- Usar as ferramentas do ambiente em vez de afirmar de memória: ler o arquivo citado no achado, rodar `ruff`, `mypy` e `pytest`. Em mudança de UI, exercer o fluxo no browser. Em mudança de ML, ler o `report.json` arquivado. Não inventar métrica.
- Não rodar a suíte de banco contra o `DATABASE_URL` de desenvolvimento sem avisar: o fixture faz `TRUNCATE`.

### Check-in de saída

- `ruff check .`, `ruff format --check .`, `mypy` nos pacotes do PR e `pytest -q` passando. Registrar skips de Postgres. Skip não é sucesso de integração.
- Neste arquivo, mudar o status daquele ARQ para `em PR` ou `fechado`. `fechado` só com o teste ou o comando que prova. Os outros IDs permanecem como estão.
- Se a rule tinha `Estado atual` para esse ID e o código passou a cumprir, apagar essa linha.
- Responder com o que mudou, o que ficou pendente e qual é o próximo bullet aberto do backlog.
- Não commitar e não abrir PR sem pedido explícito. Se o pedido existir, um branch por tema e a mensagem da seção 9.
