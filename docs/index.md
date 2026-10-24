# Aquele Trem — Documentação de Pesquisa

Documentação exploratória e evidências para o TCC. Todo experimento, decisão metodológica e resultado deve ser preservado aqui para análise futura e defesa na banca.

## Índice

| Seção | Descrição |
|-------|-----------|
| [conventions.md](conventions.md) | Como documentar descobertas (obrigatório para agentes e humanos) |
| [decisions/](decisions/) | ADRs — Architecture / Analysis Decision Records |
| [cp4-clustering/](cp4-clustering/) | Clustering de municípios MG por cultura (CP4) |
| [cp5-prediction/](cp5-prediction/) | Predição de produção agrícola MG (CP5) |
| [cp6-rag/](cp6-rag/) | Consulta em linguagem natural (CP6) |

## Checkpoints documentados

| CP | Status | Documentação |
|----|--------|--------------|
| CP0–CP3 | Concluídos | Ver `README.md` na raiz |
| CP4 | Concluído (v3; reexecução v5 com o mesmo k) | [cp4-clustering/](cp4-clustering/) — v1–v4 arquivados |
| CP5 | Concluído (v6 no protocolo de 2018–2019; v5 no protocolo anterior) | [cp5-prediction/](cp5-prediction/) — v1–v5 arquivados |
| CP6 | Concluído (v3, ferramentas SQL + documentos multigranulares) | [cp6-rag/](cp6-rag/) |
| CP8 | Concluído | Dashboard Streamlit em `app/`; ver `README.md` |
| CP9 | Aberto | Integração ponta a ponta; ver `README.md` |

## Princípio de preservação

- **Nunca sobrescrever** resultados arquivados em `docs/**/results-v*/`
- Artefatos ativos ficam em `data/processed/`; versões históricas ficam em `docs/`
- JSONs em `docs/` são rastreados pelo git (`!docs/**/*.json` no `.gitignore`)
