"""Database constants for Aquele Trem."""

from __future__ import annotations

from typing import Final

EMBEDDING_DIM: Final = 1536

CULTURA_SEED: Final[tuple[tuple[str, str], ...]] = (
    ("cafe", "Café (em grão) Total"),
    ("cafe_arabica", "Café (em grão) Arábica"),
    ("cafe_canephora", "Café (em grão) Canephora"),
    ("cana_de_acucar", "Cana-de-açúcar"),
    ("milho", "Milho (em grão)"),
    ("soja", "Soja (em grão)"),
)

EXPECTED_CULTURA_COUNT: Final = 6
EXPECTED_MUNICIPIO_COUNT: Final = 1662
# 1.662 municípios × 6 culturas × 26 anos (2000–2025).
EXPECTED_PRODUCAO_COUNT: Final = 259_272
EXPECTED_FEATURES_COUNT: Final = EXPECTED_MUNICIPIO_COUNT * EXPECTED_CULTURA_COUNT

DEFAULT_PARQUET_PATH: Final = "data/processed/pam_sudeste.parquet"
LOADER_CHUNK_SIZE: Final = 5000
