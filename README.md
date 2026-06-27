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
| Engenharia de dados | ETL, normalização 2001–2024, banco analítico |
| Agrupamento | Clustering de municípios por perfil produtivo |
| Predição | Modelos de regressão com avaliação de desempenho |
| RAG | Consulta em linguagem natural com recuperação semântica |
| Plataforma web | Dashboard + chat integrados ao backend |

---

## Escopo

| Dimensão | Definição |
|----------|-----------|
| Região | Minas Gerais (IBGE `31xxxxx`) |
| Período | 2001–2024 |
| Culturas | Soja, milho, cana-de-açúcar, café |
| Variáveis | Produção, área plantada, produtividade, valor da produção |
| Fonte | IBGE PAM — SIDRA **5457** (`data/ibge_pam_raw_dataset.csv`) |

**Fora do escopo:** clima, mercado/preços, visão computacional, IoT, fine-tuning de LLM, deep learning avançado, escopo nacional, mobile.

O arquivo `data/ibge_pam_raw_dataset.csv` contém a tabela SIDRA 5457, que unifica lavouras temporárias e permanentes em um único export wide-format (anos 2000–2024, 6 culturas, 8 variáveis com marcador `Variável -`). Não é necessário harmonizar fontes distintas.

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
    API["FastAPI"]
    FE["React"]

    IBGE --> ETL --> PG
    PG --> FEAT --> PG
    PG --> CLU --> PG
    PG --> PRED --> PG
    PG --> RAG --> API
    CLU --> API
    PRED --> API
    API --> FE
```

---

## Stack

| Camada | Tecnologias |
|--------|-------------|
| Dados | Pandas, Polars, PostgreSQL |
| ML | Scikit-learn, XGBoost |
| RAG | LlamaIndex, pgvector |
| Backend | FastAPI, SQLAlchemy, Alembic, Pydantic |
| Frontend | React, TypeScript |

---

## Estrutura do Repositório

```
aquele-trem/
├── poc/                         # PoCs de referência (não evoluir)
├── data/
│   ├── ibge_pam_raw_dataset.csv # CSV bruto IBGE SIDRA 5457 (imutável)
│   └── processed/               # Parquet normalizado
├── etl/
├── db/
├── ml/clustering/
├── ml/prediction/
├── rag/
├── api/
├── frontend/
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
    CP6 --> CP7["CP7"] --> CP8["CP8"] --> CP9["CP9"]
```

### CP0 — Fundação `[ ]`

- [ ] Estrutura de diretórios, `pyproject.toml`, Python 3.11+
- [ ] `docker-compose.yml` (PostgreSQL + pgvector)
- [ ] `.env.example`, `.gitignore`
- [ ] `ruff`, `mypy`, `pre-commit`

**DoD:** `docker compose up` sobe o banco; lint e hooks passam.

---

### CP1 — ETL `[ ]`

- [ ] Extractor SIDRA 5457 (`data/ibge_pam_raw_dataset.csv`): detecção de seções `Variável -`, parse wide-format, pivot para formato longo
- [ ] Filtro MG; seleção de 4 variáveis relevantes; tratamento de sentinelas `-`, `..`, `...`
- [ ] Saída Parquet em `data/processed/`; relatório de qualidade

**DoD:** dataset 2001–2024, 4 culturas, MG; testes nas transformações.

---

### CP2 — Banco de Dados `[ ]`

- [ ] Modelos SQLAlchemy + migrações Alembic
- [ ] Tabelas: `municipios`, `culturas`, `producao_agricola`, `features_ml`, `clusters`, `predicoes`, `documentos_rag`
- [ ] Carga idempotente; índice vetorial em `documentos_rag.embedding`

**DoD:** `alembic upgrade head` + carga com contagens validadas.

---

### CP3 — Feature Engineering `[ ]`

- [ ] Features por município/cultura: produtividade média, CAGR, volatilidade, estabilidade (CV), área e valor médios
- [ ] Persistência em `features_ml`

**DoD:** `features_ml` populada; fórmulas documentadas.

---

### CP4 — Clustering `[ ]`

- [ ] K-Means (K via cotovelo + Silhouette) e DBSCAN (comparação)
- [ ] Métricas: Silhouette, Davies-Bouldin; por cultura; persistência em `clusters`

**DoD:** clusters nomeados; relatório com métricas e visualização (PCA/t-SNE).

---

### CP5 — Predição `[ ]`

- [ ] Regressão Linear + XGBoost; features temporais (lags, médias móveis)
- [ ] Validação temporal (treino ≤2019, teste 2020–2024)
- [ ] Métricas: MAE, RMSE, R²; persistência em `predicoes`

**DoD:** previsões persistidas; comparativo de modelos por cultura.

---

### CP6 — RAG `[ ]`

- [ ] Documentos analíticos por (município, cultura): produção, tendência, cluster, estabilidade
- [ ] Embeddings em pgvector; orquestração LlamaIndex (sem fine-tuning)
- [ ] Fluxo: pergunta → embedding → busca → contexto → resposta com citação de fontes

**DoD:** perguntas de referência retornam respostas coerentes e rastreáveis.

---

### CP7 — API `[ ]`

- [ ] Rotas: `/municipios`, `/municipios/{id}/producao`, `/cluster`, `/predicao`, `/clusters`, `POST /chat`
- [ ] Pydantic, OpenAPI, CORS, camadas rota/serviço/repositório

**DoD:** `/docs` funcional; testes de integração passando.

---

### CP8 — Frontend `[ ]`

- [ ] Dashboard (mapa MG por cluster, filtros cultura/ano)
- [ ] Análise municipal (série histórica + previsão)
- [ ] Clusters e chat (`POST /chat`)

**DoD:** quatro telas integradas; build sem erros.

---

### CP9 — Integração `[ ]`

- [ ] Teste ponta a ponta (raw → chat)
- [ ] Reprodutibilidade (seeds, versões, instruções de execução)
- [ ] Resultados documentados para o TCC

**DoD:** sistema executável do zero seguindo este README.

---

## Convenções

- Conventional Commits; branches por feature
- `ruff` + `mypy` (Python); ESLint + Prettier (frontend); `pytest` em ETL/API/ML
- Camada `raw` imutável; config via ambiente (12-factor); `random_state` centralizado
- Datasets grandes fora do Git
