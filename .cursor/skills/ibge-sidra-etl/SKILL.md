---
name: ibge-sidra-etl
description: Extract and transform IBGE PAM data from SIDRA CSV export (table 5457). Use when working with SIDRA extraction, PAM data, IBGE ETL, or processing IBGE CSV files.
---

# IBGE SIDRA ETL

## Data Source

- **IBGE PAM only** — SIDRA table 5457, file `data/ibge_pam_raw_dataset.csv`
- Single export unifying temporary and permanent crops — no split between tables 1612/1613
- Dataset contains **Southeast Brazil** (MG, SP, RJ, ES) municipalities
- Do not use `poc/nasa/` or any external climate/API data

## File Structure

The CSV bundles 8 variable sections separated by `Variável -` markers:

| Line (approx) | Variable |
|---------------|----------|
| 2 | Área plantada ou destinada à colheita (Hectares) |
| 1676 | Área plantada — percentual do total geral |
| 3350 | Área colhida (Hectares) |
| 5024 | Área colhida — percentual do total geral |
| 6698 | Quantidade produzida (Toneladas) |
| 8372 | Rendimento médio da produção (Quilogramas por Hectare) |
| 10046 | Valor da produção (Mil Reais) |
| 11720 | Valor da produção — percentual do total geral |

**Variables needed for the project** (skip the percentage sections):
1. `area_plantada` — Área plantada ou destinada à colheita (Hectares)
2. `area_colhida` — Área colhida (Hectares)
3. `quantidade_produzida` — Quantidade produzida (Toneladas)
4. `rendimento_medio` — Rendimento médio da produção (Kg/Ha)
5. `valor_producao` — Valor da produção (Mil Reais)

## Wide-Format Layout

Each variable section has the same structure:

```
Row 1: table name ("Tabela 5457 - ...")
Row 2: variable name ("Variável - <name>")
Row 3: outer header ("Unidade da Federação e Município" ; "Ano x Produto ...")
Row 4: year row  (each year repeated 6 times: 2000, 2000, ..., 2025, 2025, ...)
Row 5: crop row  (Café Total, Café Arábica, Café Canephora, Cana-de-açúcar, Milho, Soja — repeated per year)
Row 6+: data     (state aggregates and municipality rows)
```

Columns per variable section = 1 (location) + 26 years × 6 crops = 157 columns. Extra SIDRA columns such as `Total` are ignored.

## SIDRA CSV Format

| Property | Value |
|----------|-------|
| Separator | `;` |
| Encoding | `utf-8-sig` |
| Quote char | `"` |
| Header | None (raw export) |

```python
df = pd.read_csv(
    path,
    sep=";",
    quotechar='"',
    header=None,
    dtype=str,
    keep_default_na=False,
    encoding="utf-8-sig",
    engine="python",
)
```

## Section Detection

| Marker | Meaning |
|--------|---------|
| `Variável -` (col 0) | Start of a new variable sub-table |
| `Fonte:` (col 0) | End of data block — trim here |

Algorithm:
1. Find all rows matching `^\s*Variável\s*-` in column 0
2. Rows 3–5 after each marker are multi-level headers (skip for parsing)
3. Data starts at row 6 after the marker; ends at next `Variável -` or `Fonte:`
4. Drop fully empty rows

## Sentinel Values

```python
SENTINEL_ZERO = "-"       # → 0.0
SENTINEL_NA = ".."        # → None (NaN in output)
SENTINEL_MISSING = "..."  # → np.nan
```

## Sudeste Region Filter

Municipality rows use the pattern `"Nome do Município (UF)"`. State aggregate rows (no suffix) are discarded.

```python
SUDESTE_UFS = frozenset({"MG", "SP", "RJ", "ES"})
LOCATION_PATTERN = r"^(?P<municipio>.+?)\s*\((?P<estado>[A-Z]{2})\)$"

# Keep only Sudeste municipality rows; extract estado and clean name
df = filter_sudeste(df, location_col="localidade")
```

## Pivot to Long Format

After parsing each variable section wide → melt to long:

```python
# Column keys: "{year}__{crop_slug}" e.g. "2000__soja"
# Output: estado | municipio | ano | cultura | {variable_name}
df_long = wide_to_long(df, variable_name="area_plantada")
```

## Target Crops

Six crop slugs in the Parquet output:

| SIDRA label | Slug |
|---|---|
| Soja (em grão) | `soja` |
| Milho (em grão) | `milho` |
| Cana-de-açúcar | `cana_de_acucar` |
| Café (em grão) Total | `cafe` |
| Café (em grão) Arábica | `cafe_arabica` |
| Café (em grão) Canephora | `cafe_canephora` |

### Coffee aggregation rule

When breakdown is available, IBGE reports: **Total = Arábica + Canephora** (treating `-` as zero).
When only Total is reported, sub-varieties are `NaN` in the output (~14k municipality-years).

### Analytical usage

- Coffee composition → use `cafe_arabica` + `cafe_canephora`
- Aggregate coffee view / municipalities without breakdown → use `cafe`
- ML features (CP4/CP5): use sub-varieties **or** total, never both in the same feature vector

## Period

**2000–2025** (full range included in project scope). Years after `YEAR_MAX` in the SIDRA export are ignored.

## Output

- Processed Parquet: `data/processed/pam_sudeste.parquet`
- Quality report: `data/processed/quality_report.json`
- Natural key: `(estado, municipio, ano, cultura)`
- Pipeline must be idempotent
- Quality report: row counts, null rates, year coverage, per-state breakdown, coffee aggregation metrics

## Production Module Layout

```
etl/
├── constants.py
├── extractors/
│   └── sidra_5457.py
├── transformers/
│   ├── sentinels.py
│   ├── region_filter.py
│   └── pivot.py
├── loaders/
│   └── parquet_writer.py
└── pipeline.py
```

Run: `python -m etl.pipeline`

## Reference Files

- `poc/ibge/deprecated_first_poc/split_table.py` — legacy splitter (reference only)
- `poc/ibge/pam/notebooks/raw.ipynb` — `clean_value()`, municipality analysis functions
