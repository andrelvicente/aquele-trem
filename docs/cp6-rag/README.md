# CP6 — RAG

Consulta em linguagem natural sobre produção agrícola municipal de Minas Gerais, com recuperação semântica via pgvector e orquestração LlamaIndex.

## Objetivo

Gerar documentos analíticos por par (município, cultura), indexá-los com embeddings OpenAI e responder perguntas com citações rastreáveis.

## Arquitetura

```mermaid
flowchart LR
    DB[(PostgreSQL)]
    GEN[rag/documents/generator.py]
    EMB[rag/store/embedder.py]
    LOAD[rag/store/loader.py]
    RET[rag/query/retriever.py]
    ENG[rag/query/engine.py]
    LLM[OpenAI ou Gemini]

    DB --> GEN --> EMB --> LOAD --> DB
    DB --> RET --> ENG --> LLM
```

| Componente | Responsabilidade |
|------------|------------------|
| `generator.py` | Texto analítico (produção, CAGR, cluster, estabilidade, previsão) |
| `embedder.py` | Embeddings OpenAI (`text-embedding-3-small`, 1536 dims) |
| `loader.py` | Upsert idempotente em `documentos_rag` |
| `retriever.py` | Busca pgvector (cosine distance) |
| `engine.py` | LlamaIndex `RetrieverQueryEngine` + citações |

## Pré-requisitos

1. Banco populado: `make dev`, `alembic upgrade head`, `python -m db.loaders`
2. Features: `python -m ml.features`
3. Clustering: `python -m ml.clustering`
4. Predição: `python -m ml.prediction`
5. Variáveis de ambiente (ver `.env.example`):

```bash
LLM_PROVIDER=openai          # ou gemini
OPENAI_API_KEY=sk-...        # obrigatório para embeddings
GEMINI_API_KEY=...           # obrigatório se LLM_PROVIDER=gemini
LLM_MODEL=gpt-4o-mini        # opcional; default por provider
EMBEDDING_MODEL=text-embedding-3-small
RAG_TOP_K=5
RAG_BATCH_SIZE=100
```

## Execução

### Ingestão (gerar + embeddar + persistir)

```bash
python -m rag.pipeline
```

Relatório em `data/processed/rag/report.json`.

Para testes locais sem chamadas à API de embedding:

```bash
python -m rag.pipeline --skip-embed
```

### Consulta (Python)

```python
from db.session import get_session
from rag.query.engine import RAGQueryEngine

with get_session() as session:
    engine = RAGQueryEngine(session)
    response = engine.ask("Qual foi a evolução da produção de soja em Uberlândia?")
    print(response.answer)
    for source in response.sources:
        print(source.municipio, source.cultura, source.excerpt[:80])
```

## DoD

- [ ] `python -m rag.pipeline` popula `documentos_rag` com embeddings
- [ ] Perguntas de referência retornam respostas coerentes e rastreáveis
- [ ] Testes em `tests/rag/` passando
- [ ] `LLM_PROVIDER=gemini` configurável

## Decisões

- **Embedding fixo OpenAI 1536 dims** — compatível com índice HNSW existente em CP2
- **LLM configurável** — OpenAI ou Gemini via env; caminho para self-hosted no futuro
- **Retriever customizado** — schema `documentos_rag` (municipio_id, cultura_id, conteudo) difere do layout padrão LlamaIndex PGVectorStore

## Referências

- Padrões: `.cursor/rules/rag-patterns.mdc`
- Migração: `alembic/versions/0002_documentos_rag_unique_pair.py` (unique municipio+cultura)
