# ADR 006: Estender o recorte PAM para 2000–2025

## Status

Aceito

## Contexto

A tabela SIDRA 5457 passou a publicar o ano de 2025. O export em `data/ibge_pam_raw_dataset.csv` (obtido em 23 de outubro de 2026) já traz 2025 para as seis culturas do projeto, com cobertura de sentinelas `...` semelhante à de 2024 (cerca de 0,1% em Minas Gerais). O ETL descartava esse ano porque `YEAR_MAX` era 2024.

O dado de 2025 pode ainda ser preliminar e sujeito a revisão pelo IBGE. O recorte científico anterior (v1–v4 da predição e v1–v2 do clustering) permanece arquivado e não é sobrescrito.

## Decisão

1. `YEAR_MAX = 2025` em `etl/constants.py`. Anos posteriores a 2025 continuam descartados.
2. `EXPECTED_PRODUCAO_COUNT = 259_272` em `db/constants.py` (1.662 municípios × 6 culturas × 26 anos). Municípios (1.662), culturas (6) e `features_ml` (9.972) não mudam de cardinalidade.
3. Predição (CP5 v5): treino permanece `≤ 2019`; o teste passa a ser **2020–2025** (`TEST_START_YEAR` inalterado). Não há deslizamento da janela de treino.
4. RAG: `FORECAST_YEAR = 2025`, último ano com observação real (previsão one-step com lags observados, não projeção fora da amostra).
5. A interface deriva o rótulo de período de `YEAR_MIN`/`YEAR_MAX`.

## Consequências

- `producao_agricola` cresce de 249.300 para 259.272 linhas. Sem mudança de schema e sem migração Alembic.
- Features agregadas (CAGR, volatilidade, CV, médias) passam a incluir 2025. Nomes e perfis de cluster podem mudar em relação à v2 do CP4.
- A v5 da predição **não é comparável 1:1** com a v4: o teste tem seis anos (2020–2025) em vez de cinco. A comparação deve declarar essa diferença. O modelo continua treinado só até 2019, então as previsões de 2020–2024 podem ser relidas no mesmo `report.json` filtrando `ano <= 2024`.
- Resultados novos: `docs/cp4-clustering/results-v3/` e `docs/cp5-prediction/results-v5/`. v1–v2 (CP4) e v1–v4 (CP5) permanecem intactos.
- Reprocessamento: `python -m etl.pipeline`, `alembic upgrade head`, `python -m db.loaders`, `python -m ml.features`, `python -m ml.clustering`, `python -m ml.prediction`, `python -m rag.pipeline`.
- Clustering e predição gravam um `run_id` novo (a chave única inclui `run_id`). A consulta municipal usa o `run_id` da linha mais recente para não misturar execuções.

## Referências

- Código: `etl/constants.py`, `db/constants.py`, `ml/prediction/constants.py`, `rag/constants.py`
- Análise: `docs/cp4-clustering/analysis-v3.md`, `docs/cp5-prediction/analysis-v5.md`
