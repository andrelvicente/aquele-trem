---
name: ibge-sidra-etl
description: >-
  Parse the SIDRA 5457 PAM CSV into long Parquet. Use when changing the
  extractor, sentinels, region filter, pivot, or crop slugs.
---

# IBGE SIDRA ETL

Source: `data/ibge_pam_raw_dataset.csv` (table 5457, Sudeste). One wide export. Do not split tables 1612/1613. Do not use `poc/`.

Read with `sep=";"`, `header=None`, `dtype=str`, `keep_default_na=False`, `encoding="utf-8-sig"`. `"-"` must arrive as text.

Eight sections start at `Variável -` in column 0 and end at the next marker or `Fonte:`. Skip the three percentage sections. Keep:

| Slug | SIDRA label |
|------|-------------|
| `area_plantada` | Área plantada ou destinada à colheita |
| `area_colhida` | Área colhida |
| `quantidade_produzida` | Quantidade produzida |
| `rendimento_medio` | Rendimento médio da produção |
| `valor_producao` | Valor da produção |

The marker row is `Variável -`. The year row is two lines below it, the crop row is three lines below it, and data starts four lines below it (`etl/extractors/sidra_5457.py`). Ignore a `Total` column. Melt to `estado, municipio, ano, cultura` plus the measure. Natural key: `(estado, municipio, ano, cultura)`.

Municipality cells match `Nome (UF)`. Keep UF in `{MG, SP, RJ, ES}`. Drop state aggregates.

```python
if text == "-":
    return 0.0
if text in {"..", "..."}:
    return None
```

Estado atual: ARQ-001. `etl/transformers/sentinels.py` still returns `float("nan")`.

Crop slugs: `soja`, `milho`, `cana_de_acucar`, `cafe`, `cafe_arabica`, `cafe_canephora`. When the breakdown exists, total coffee is arábica plus canephora, with `"-"` as zero. A missing variety stays `None`. CP4 and CP5 use the varieties or the total, never both in one vector.

Years: 2000–2025. Output: `data/processed/pam_sudeste.parquet` and `quality_report.json`. Duplicate natural keys abort before `write_parquet`. Run: `python -m etl.pipeline`.
