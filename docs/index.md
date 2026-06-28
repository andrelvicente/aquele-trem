# Aquele Trem — Documentação de Pesquisa

Documentação exploratória e evidências para o TCC. Todo experimento, decisão metodológica e resultado deve ser preservado aqui para análise futura e defesa na banca.

## Índice

| Seção | Descrição |
|-------|-----------|
| [conventions.md](conventions.md) | Como documentar descobertas (obrigatório para agentes e humanos) |
| [decisions/](decisions/) | ADRs — Architecture / Analysis Decision Records |
| [cp4-clustering/](cp4-clustering/) | Clustering de municípios MG por cultura (CP4) |
| [cp5-prediction/](cp5-prediction/) | Predição de produção agrícola MG (CP5) |

## Checkpoints documentados

| CP | Status | Documentação |
|----|--------|--------------|
| CP0–CP3 | Concluídos | Ver `README.md` na raiz |
| CP4 | Concluído (v1 arquivado; v2 após melhorias) | [cp4-clustering/](cp4-clustering/) |
| CP5 | Em andamento (v3) | [cp5-prediction/](cp5-prediction/) — v1/v2 arquivados |
| CP6–CP9 | Pendente | Criar `docs/cp{N}-*/` ao iniciar cada fase |

## Princípio de preservação

- **Nunca sobrescrever** resultados arquivados em `docs/**/results-v*/`
- Artefatos ativos ficam em `data/processed/`; versões históricas ficam em `docs/`
- JSONs em `docs/` são rastreados pelo git (`!docs/**/*.json` no `.gitignore`)
