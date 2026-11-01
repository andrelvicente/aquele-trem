# Aquele Trem

Plataforma inteligente para análise, agrupamento, predição e consulta da produção agrícola municipal de Minas Gerais utilizando clustering, modelos preditivos e RAG.

> TCC — modelo híbrido (60% científico / 40% sistema). Autor: André Luiz Vicente Silva.

---

## Problema e Objetivos

**Problema:** Como agrupamento, modelos preditivos e RAG podem auxiliar na análise da produção agrícola municipal de Minas Gerais?

**Hipótese:** Municípios mineiros podem ser agrupados em perfis agrícolas distintos a partir de séries históricas, permitindo previsões e consultas em linguagem natural.

**Objetivo geral:** Desenvolver plataforma para analisar, agrupar, prever e consultar dados históricos da PAM/IBGE.

| Objetivo específico | Entrega |
|---------------------|---------|
| Engenharia de dados | ETL, normalização 2000–2025, banco analítico |
| Agrupamento | Clustering de municípios por perfil produtivo |
| Predição | Modelos de regressão com avaliação de desempenho |
| RAG | Consulta em linguagem natural com recuperação semântica |
| Plataforma web | Dashboard + chat integrados ao backend |

---

## Escopo

| Dimensão | Definição |
|----------|-----------|
| Região | Sudeste — MG, SP, RJ, ES |
| Período | 2000–2025 |
| Culturas | Soja, milho, cana-de-açúcar, café (total, arábica, canephora) |
| Variáveis | Produção, área plantada, produtividade, valor da produção |
| Fonte | IBGE PAM — SIDRA **5457** (`data/ibge_pam_raw_dataset.csv`, versionado) |

**Fora do escopo:** clima, mercado/preços, visão computacional, IoT, fine-tuning de LLM, deep learning avançado, escopo nacional, mobile.

O arquivo `data/ibge_pam_raw_dataset.csv` está no git e é a exceção de `data/`. Parquet e saídas de modelo ficam de fora. Ele contém a tabela SIDRA 5457, que unifica lavouras temporárias e permanentes em um único export wide-format (anos 2000–2025, 6 culturas, variáveis com marcador `Variável -`). A primeira coluna é `Brasil, Grande Região e Município`, no formato `Nome (UF)`. O extrato não traz código de município: a identidade municipal é o par nome e UF. O ETL descarta anos fora de 2000–2025. Não é necessário harmonizar fontes distintas.

---

## Arquitetura

```mermaid
flowchart TD
    IBGE["IBGE SIDRA 5457\nibge_pam_raw_dataset.csv"]
    ETL["ETL"]
    PG[("PostgreSQL + pgvector")]
    FEAT["Features"]
    CLU["Clustering"]
    PRED["Predição"]
    RAG["RAG"]
    APP["Streamlit"]

    IBGE --> ETL --> PG
    PG --> FEAT --> PG
    PG --> CLU --> PG
    PG --> PRED --> PG
    PG --> RAG --> APP
    CLU --> APP
    PRED --> APP
```

---

## Stack

| Camada | Tecnologias |
|--------|-------------|
| Linguagem | Python 3.12 |
| Dados | Pandas, Polars, PostgreSQL |
| ML | Scikit-learn, XGBoost |
| RAG | LlamaIndex, pgvector |
| Backend | SQLAlchemy, Alembic, Pydantic |
| Interface | Streamlit, Plotly, Folium |

---

## Estrutura do Repositório

```
aquele-trem/
├── poc/                         # PoCs de referência (não evoluir)
├── pyproject.toml               # Monorepo Python (deps + tooling)
├── docker-compose.yml           # PostgreSQL + pgvector
├── data/
│   ├── ibge_pam_raw_dataset.csv # CSV bruto IBGE SIDRA 5457 (imutável)
│   └── processed/               # Parquet normalizado
├── etl/
├── db/
├── ml/clustering/
├── ml/prediction/
├── ml/features/
├── rag/
├── app/                         # Streamlit (CP8)
└── tests/
```

---

## Checkpoints

Legenda: `[ ]` pendente · `[~]` em andamento · `[x]` concluído.

Cada CP só fecha quando o **DoD** for atendido.

```mermaid
flowchart LR
    CP0["CP0"] --> CP1["CP1"] --> CP2["CP2"] --> CP3["CP3"]
    CP3 --> CP4["CP4"]
    CP3 --> CP5["CP5"]
    CP4 --> CP6["CP6"]
    CP5 --> CP6
    CP6 --> CP8["CP8"] --> CP9["CP9"]
```

### CP0 — Fundação `[x]`

- [x] Estrutura de diretórios, `pyproject.toml`, Python 3.12
- [x] `docker-compose.yml` (PostgreSQL 16 + pgvector)
- [x] `.env.example`, `.gitignore`
- [x] `ruff`, `mypy`, CI no GitHub Actions

**DoD:** `docker compose up` sobe o banco; CI passa (lint, typecheck, test). ✅

---

## Setup (CP0)

**Requisitos:** Python 3.12, Docker.

```bash
# 1. Ambiente Python
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e . --no-deps

# 2. Variáveis de ambiente
cp .env.example .env
# A porta do Postgres é POSTGRES_PORT. A aplicação monta a URL com ela.
# Se definir DATABASE_URL, use a mesma porta.

# 3. Banco de dados
docker compose up -d
alembic upgrade head

# 4. Dados — o CSV SIDRA 5457 já está versionado
python -m etl.pipeline
python -m db.loaders

# 5. Features, agrupamento e predição
python -m ml.features
python -m ml.clustering
python -m ml.prediction

# 6. Glossário do chat. A ingestão chama a API de embedding e precisa de chave.
python -m rag.pipeline

# 7. App Streamlit (CP8)
streamlit run app/main.py
```

`make setup` para no carregamento da PAM. Não chama `ml.features`, `ml.clustering`, `ml.prediction` nem `rag.pipeline`, e não chama a API de embedding.

---

### CP1 — ETL `[x]`

- [x] Extractor SIDRA 5457 (`data/ibge_pam_raw_dataset.csv`): detecção de seções `Variável -`, parse wide-format, pivot para formato longo (`etl/extractors/sidra_5457.py`)
- [x] Filtro Sudeste (MG, SP, RJ, ES): `etl/transformers/region_filter.py`
- [x] 5 variáveis: `area_plantada`, `area_colhida`, `quantidade_produzida`, `rendimento_medio`, `valor_producao`
- [x] Tratamento de sentinelas `-` → `0.0`, `..` e `...` → `None` (`etl/transformers/sentinels.py`)
- [x] Saída Parquet em `data/processed/pam_sudeste.parquet` (259.272 linhas); relatório de qualidade JSON
- [x] 13 testes passando em `tests/etl/`

**DoD:** dataset 2000–2025, 6 culturas (soja, milho, cana-de-açúcar, café total, arábica, canephora), Sudeste (4 UFs: ES, MG, RJ, SP), colunas `estado`/`municipio`/`ano`/`cultura`; sem duplicatas; testes passando. ✅

```bash
python -m etl.pipeline
```

---

### CP2 — Banco de Dados `[x]`

- [x] Modelos SQLAlchemy + migrações Alembic
- [x] Tabelas: `municipios`, `culturas`, `producao_agricola`, `features_ml`, `clusters`, `predicoes`, `documentos_rag`
- [x] Carga idempotente; índice vetorial HNSW em `documentos_rag.embedding`
- [x] 8 testes passando em `tests/db/`

**DoD:** `alembic upgrade head` + carga com contagens validadas (6 culturas, 1.662 municípios, 259.272 linhas). ✅

```bash
make dev
alembic upgrade head
python -m db.loaders
```

---

### CP3 — Feature Engineering `[x]`

- [x] Features por município/cultura: produtividade média, CAGR, volatilidade, estabilidade (CV), área e valor médios (`ml/features/compute.py`)
- [x] Persistência em `features_ml` (`ml/features/loader.py`)

**Fórmulas** (agregação 2000–2025, ignorando nulos):

| Coluna | Fonte | Fórmula |
|--------|-------|---------|
| `produtividade_media` | `rendimento_medio` | média aritmética |
| `cagr` | `quantidade_produzida` | `exp(β) − 1` com β da regressão OLS log-linear sobre anos com produção > 0 (ver ADR em `docs/decisions/001-cagr-robust-log-ols.md`) |
| `volatilidade` | `quantidade_produzida` | desvio-padrão amostral (ddof=1) |
| `cv` | `quantidade_produzida` | `std / média` (ddof=1) |
| `area_media` | `area_plantada` | média aritmética |
| `valor_medio` | `valor_producao` | média aritmética |

**DoD:** `features_ml` populada (~9.972 linhas); fórmulas documentadas. ✅

```bash
python -m ml.features
```

---

### CP4 — Clustering `[x]`

- [x] K-Means (K via Silhouette; curva de cotovelo no relatório) e DBSCAN (grade `eps`/`min_samples`)
- [x] Métricas: Silhouette, Davies-Bouldin; por cultura; municípios de MG; persistência em `clusters`
- [x] Nomeação automática por perfil de centroides; visualização PCA/t-SNE (Plotly HTML)

**DoD:** clusters nomeados; relatório com métricas e visualização (PCA/t-SNE). ✅

Escopo: municípios de **MG** (`municipios.estado == "MG"`), uma execução por cultura. Saídas em `data/processed/clustering/` (`report.json` + HTML por cultura/algoritmo). Documentação e análise crítica em `docs/cp4-clustering/`.

```bash
python -m ml.clustering
```

Pré-requisito: `features_ml` populada (`python -m ml.features`).

---

### CP5 — Predição `[x]`

- [x] Regressão Linear, XGBoost, Ridge, `linear_within`, baseline persistência
- [x] Features temporais + exógenas PAM (11 features); ffill PAM (v4)
- [x] Validação temporal (treino ≤2019, teste 2020–2025)
- [x] Métricas: MAE, RMSE, R², R² within, MAE relativo; persistência em `predicoes`
- [x] Diagnósticos de cobertura, simulação multi-step, plots HTML
- [x] Documentação: ADRs 002–005, análises v1–v4, `analysis-final.md`

**DoD:** previsões persistidas; comparativo de modelos por cultura; execução vigente em `docs/cp5-prediction/results-v6/`, com `best_model` pelo menor `rmse_validacao` de 2018–2019 (ADR 011). A v5, que escolhia pelo RMSE de teste, permanece arquivada. ✅

```bash
python -m ml.prediction   # pré-requisito: producao_agricola populada
```

Documentação: `docs/cp5-prediction/`

---

### CP6 — RAG `[x]`

- [x] Documentos analíticos por (município, cultura): produção, tendência, cluster, estabilidade
- [x] Documentos também por município, cultura estadual, cluster, glossário e par sem produção
- [x] Embeddings em pgvector; orquestração LlamaIndex (sem fine-tuning)
- [x] Fluxo numérico: pergunta → parser → ferramenta SQL → render citado (o LLM não escreve SQL)
- [x] Fluxo de glossário e narrativa: busca lexical + vetorial (RRF) → resposta com citação

**DoD:** perguntas de referência retornam respostas coerentes e rastreáveis. ✅

```bash
python -m rag.pipeline   # pré-requisito: CP3–CP5 executados
```

Documentação: `docs/cp6-rag/`

---

### CP8 — Interface Streamlit `[x]`

- [x] Dashboard: mapa MG por cluster (folium), filtros cultura/algoritmo
- [x] Mapa de calor: cultura predominante de cada município, ou uma cultura, medida e período
- [x] Análise municipal: série histórica + previsão (Plotly)
- [x] Tabelas de clusters (`st.dataframe`)
- [x] Chat RAG (`st.chat_message` / `st.chat_input`)

**DoD:** cinco telas integradas; `streamlit run app/main.py` sem erros. ✅

```bash
streamlit run app/main.py
```

Estrutura: `app/main.py`, `app/pages/` (5 telas), `app/queries/` (acesso ao PostgreSQL).
Pré-requisitos: CP1–CP6 executados; PostgreSQL ativo; chave LLM no `.env` para o chat RAG.

---

### CP9 — Integração `[ ]`

- [ ] Teste ponta a ponta (raw → resposta citada). Continua dependente de banco local e não foi executado nesta revisão
- [x] O README chega até o chat: `python -m rag.pipeline` está no Setup, antes do Streamlit
- [ ] Resultados documentados para o TCC

**DoD:** sistema executável do zero seguindo este README.

---

## Convenções

- Python 3.12; `ruff` + `mypy` (strict); `pytest` em ETL/ML
- Conventional Commits; branches por feature (`feature/cp{N}-{descrição}`)
- Camada `raw` imutável; config via ambiente (12-factor); `random_state = 42` centralizado em `ml/constants.py`
- Datasets grandes fora do Git (`*.csv`, `*.parquet`, `data/`)
