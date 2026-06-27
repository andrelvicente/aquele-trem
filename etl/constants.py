"""ETL constants for IBGE PAM SIDRA 5457 processing."""

from __future__ import annotations

import re
from typing import Final

import numpy as np

SENTINEL_ZERO: Final = "-"
SENTINEL_NA: Final = ".."
SENTINEL_MISSING: Final = "..."

SENTINEL_MAP: Final[dict[str, float | None]] = {
    SENTINEL_ZERO: 0.0,
    SENTINEL_NA: None,
    SENTINEL_MISSING: np.nan,
}

SUDESTE_UFS: Final[frozenset[str]] = frozenset({"MG", "SP", "RJ", "ES"})

LOCATION_PATTERN: Final = re.compile(r"^(?P<municipio>.+?)\s*\((?P<estado>[A-Z]{2})\)$")

YEAR_MIN: Final = 2000
YEAR_MAX: Final = 2024

CROP_SIDRA_TO_SLUG: Final[dict[str, str]] = {
    "Café (em grão) Total": "cafe",
    "Café (em grão) Arábica": "cafe_arabica",
    "Café (em grão) Canephora": "cafe_canephora",
    "Cana-de-açúcar": "cana_de_acucar",
    "Milho (em grão)": "milho",
    "Soja (em grão)": "soja",
}

COFFEE_CROPS: Final[frozenset[str]] = frozenset({"cafe", "cafe_arabica", "cafe_canephora"})
COFFEE_AGGREGATION_TOLERANCE: Final = 0.01

TARGET_CROPS: Final[frozenset[str]] = frozenset(CROP_SIDRA_TO_SLUG.values())

VARIABLE_MARKERS: Final[dict[str, str]] = {
    "area_plantada": "Área plantada ou destinada à colheita (Hectares)",
    "area_colhida": "Área colhida (Hectares)",
    "quantidade_produzida": "Quantidade produzida (Toneladas)",
    "rendimento_medio": "Rendimento médio da produção (Quilogramas por Hectare)",
    "valor_producao": "Valor da produção (Mil Reais)",
}

SKIP_VARIABLE_PATTERNS: Final[tuple[str, ...]] = ("percentual do total geral",)

LOCATION_COL: Final = "localidade"
MAX_CSV_COLUMNS: Final = 256

DEFAULT_RAW_PATH: Final = "data/ibge_pam_raw_dataset.csv"
DEFAULT_OUTPUT_DIR: Final = "data/processed"
OUTPUT_PARQUET: Final = "pam_sudeste.parquet"
OUTPUT_QUALITY_REPORT: Final = "quality_report.json"

OUTPUT_COLUMNS: Final[tuple[str, ...]] = (
    "estado",
    "municipio",
    "ano",
    "cultura",
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
)
