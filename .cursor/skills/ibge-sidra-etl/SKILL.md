---
name: ibge-sidra-etl
description: Extract and transform IBGE PAM data from SIDRA CSV exports (tables 1612 and 1613). Use when working with SIDRA extraction, PAM data, IBGE ETL, or processing IBGE CSV files.
---

# IBGE SIDRA ETL

## Data Source

- **IBGE PAM only** — SIDRA tables 1612 (temporary crops) and 1613 (permanent crops/coffee)
- Do not use `poc/nasa/` or any external climate/API data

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

SIDRA exports bundle multiple variables in one file:

| Marker | Meaning |
|--------|---------|
| `Variável -` (col 0) | Start of a new sub-table |
| `Município` (col 0) | Header row for municipality data |
| `Fonte:` (col 0) | End of data block — trim here |

Algorithm (from `poc/ibge/pam/split_table.py`):

1. Find all rows matching `^\s*Variável\s*-` in column 0
2. For each section, locate the last consecutive `Município` row as header
3. Data starts after header; ends at next `Variável -` or `Fonte:`
4. Drop fully empty rows

## Sentinel Values

```python
SENTINEL_ZERO = "-"       # → 0.0
SENTINEL_NA = ".."        # → None
SENTINEL_MISSING = "..."  # → np.nan
```

In PoC, sentinels are replaced with descriptive strings before export. In production ETL, map directly to numeric types.

## MG Filter

```python
df = df[df["municipio_code"].astype(str).str.startswith("31")]
```

Strip state suffix from municipality names: `re.sub(r'\s*\([^)]*\)', '', name)`

## Area Variable Harmonization

| Table | Variable | Harmonized name |
|-------|----------|-----------------|
| 1612 | Área plantada | `area_plantada` |
| 1613 | Área destinada à colheita | `area_plantada` |

Rename 1613 area column to `area_plantada` before merging with 1612.

## Filename Slugify

```python
def slugify(txt: str) -> str:
    txt = re.sub(r'^\s*Variável\s*-\s*', '', str(txt), flags=re.IGNORECASE)
    txt = re.sub(r'[\\/*?:"<>|#%{}$!@+=`~^;,\s]+', '_', txt.strip())
    return re.sub(r'_+', '_', txt).strip('_') or "subtabela"
```

## Target Crops

Filter to: soy (`Soja`), corn (`Milho`), sugarcane (`Cana-de-açúcar`), coffee (`Café`).

## Output

- Processed Parquet in `data/processed/`
- Pipeline must be idempotent
- Quality report: row counts, null rates, year coverage (2001–2024)

## Reference Files

- `poc/ibge/pam/split_table.py` — CSV splitter for SIDRA 1613
- `poc/ibge/pam/notebooks/raw.ipynb` — `clean_value()`, municipality analysis functions

## Production Module Layout

```
etl/
├── extractors/
│   ├── sidra_1612.py
│   └── sidra_1613.py
├── transformers/
│   ├── sentinels.py
│   ├── mg_filter.py
│   └── harmonize.py
├── loaders/
│   └── parquet_writer.py
└── pipeline.py
```
