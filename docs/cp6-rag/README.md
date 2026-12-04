# CP6 — RAG

Consulta em linguagem natural sobre produção agrícola municipal de Minas Gerais. Números vêm de ferramentas SQL. Glossário e perfil usam busca lexical e vetorial.

## Objetivo

Cobrir o PAM de Minas Gerais (2000–2025) com documentos em vários grãos e com ferramentas que leem a tabela, sem text-to-SQL e sem o LLM inventar grandeza.

## Arquitetura

```mermaid
flowchart TD
    pergunta[Pergunta] --> parser[QueryIntent]
    parser --> roteador[Roteador]
    roteador -->|número| ferramenta[rag/tools]
    roteador -->|glossário ou narrativa| busca[Retriever RRF]
    roteador -->|fora de escopo| recusa[Recusa]
    ferramenta --> render[Render pt-BR]
    render --> narrativa[LLM opcional]
    narrativa --> verifica[Verificador numérico]
    busca --> narrativa
```

| Componente | Responsabilidade |
|------------|------------------|
| `rag/query/intent.py` | Parser determinístico e herança de slots |
| `rag/query/router.py` | Escolhe ferramenta, busca, recusa ou esclarecimento |
| `rag/tools/` | SQL parametrizado; o número sai de `ToolResult` |
| `rag/answer/` | Render, narrativa com temperatura 0 e verificador |
| `rag/documents/` | Par, par sem produção, município, cultura, cluster, glossário |
| `rag/query/retriever.py` | Vetor + lexical, fusão RRF, corte em `rag_top_k` |
| `rag/store/loader.py` | Upsert por `(doc_tipo, chave)` e limpeza de órfãos |

A análise v3 está em [analysis-v3.md](analysis-v3.md). Decisões: ADR 007 e ADR 008.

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
RAG_CANDIDATES=20
RAG_RRF_K=60
RAG_BATCH_SIZE=100
```

Perguntas numéricas respondem sem chave de LLM. A chave continua obrigatória para embeddings e para a narrativa.

## Execução

### Ingestão (gerar + embeddar + persistir)

```bash
python -m rag.pipeline
```

Relatório em `data/processed/rag/report.json`.

Para testes locais sem chamadas à API de embedding (grava `NULL`, nunca vetor zero):

```bash
python -m rag.pipeline --skip-embed
python -m rag.pipeline --types glossario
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
