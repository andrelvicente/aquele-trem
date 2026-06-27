"""Extractor for IBGE SIDRA table 5457 wide-format CSV."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

from etl.constants import (
    CROP_SIDRA_TO_SLUG,
    LOCATION_COL,
    MAX_CSV_COLUMNS,
    SKIP_VARIABLE_PATTERNS,
    VARIABLE_MARKERS,
    YEAR_MAX,
    YEAR_MIN,
)

logger = logging.getLogger(__name__)

_VARIABLE_PATTERN = re.compile(r"^\s*Variável\s*-\s*(.+)$", re.IGNORECASE)


def read_raw_csv(path: Path) -> pd.DataFrame:
    """Read the raw SIDRA CSV with padded column names for ragged rows."""
    return pd.read_csv(
        path,
        sep=";",
        quotechar='"',
        header=None,
        names=[f"c{i}" for i in range(MAX_CSV_COLUMNS)],
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
        engine="python",
    )


def _slugify_variable(label: str) -> str | None:
    """Map a SIDRA variable label to an internal slug, or None if skipped."""
    normalized = label.strip()
    if any(pattern in normalized.lower() for pattern in SKIP_VARIABLE_PATTERNS):
        return None
    for slug, marker in VARIABLE_MARKERS.items():
        if marker in normalized:
            return slug
    return None


def _find_section_starts(df: pd.DataFrame) -> list[int]:
    col0 = df.iloc[:, 0].fillna("").astype(str)
    return [int(i) for i in col0[col0.str.match(r"^\s*Variável\s*-", case=False, na=False)].index]


def _trim_data_end(df: pd.DataFrame, data_start: int, data_end: int) -> int:
    col0 = df.iloc[data_start:data_end, 0].fillna("").astype(str)
    fonte_pos = [int(i) for i in col0[col0.str.startswith("Fonte:", na=False)].index]
    if fonte_pos:
        return min(fonte_pos)
    return data_end


def _build_target_columns(
    year_row: pd.Series,
    crop_row: pd.Series,
) -> dict[str, tuple[int, int, str]]:
    """Build mapping from internal column name to (col_idx, year, crop_slug)."""
    years = year_row.iloc[1:].replace("", pd.NA).ffill()
    crops = crop_row.iloc[1:]
    columns: dict[str, tuple[int, int, str]] = {}

    for col_idx, (year_raw, crop_raw) in enumerate(zip(years, crops, strict=False), start=1):
        year_str = str(year_raw).strip() if pd.notna(year_raw) else ""
        crop_str = str(crop_raw).strip()
        if not year_str or not crop_str:
            continue
        if crop_str not in CROP_SIDRA_TO_SLUG:
            continue
        try:
            year = int(year_str)
        except ValueError:
            continue
        if year < YEAR_MIN or year > YEAR_MAX:
            continue
        crop_slug = CROP_SIDRA_TO_SLUG[crop_str]
        col_name = f"{year}__{crop_slug}"
        columns[col_name] = (col_idx, year, crop_slug)

    return columns


def _extract_section(
    df: pd.DataFrame,
    start_idx: int,
    end_idx: int,
    variable_slug: str,
) -> pd.DataFrame:
    """Extract one variable section as a wide DataFrame with target crop columns only."""
    year_row = df.iloc[start_idx + 2]
    crop_row = df.iloc[start_idx + 3]
    data_start = start_idx + 4
    data_end = _trim_data_end(df, data_start, end_idx)

    target_cols = _build_target_columns(year_row, crop_row)
    if not target_cols:
        logger.warning("No target columns found for variable %s", variable_slug)
        return pd.DataFrame(columns=[LOCATION_COL])

    sub = df.iloc[data_start:data_end].copy()
    sub = sub[~sub.apply(lambda row: all(str(v).strip() == "" for v in row), axis=1)]
    if sub.empty:
        return pd.DataFrame(columns=[LOCATION_COL, *target_cols.keys()])

    last_used = max(idx for idx, _, _ in target_cols.values())
    sub = sub.iloc[:, : last_used + 1]

    records: dict[str, list[str]] = {LOCATION_COL: sub.iloc[:, 0].astype(str).tolist()}
    for col_name, (col_idx, _, _) in target_cols.items():
        if col_idx < sub.shape[1]:
            records[col_name] = sub.iloc[:, col_idx].astype(str).tolist()
        else:
            records[col_name] = [""] * len(sub)

    return pd.DataFrame(records)


def extract_sections(path: Path) -> dict[str, pd.DataFrame]:
    """Extract target variable sections from a SIDRA 5457 CSV file."""
    df = read_raw_csv(path)
    starts = _find_section_starts(df)
    if not starts:
        msg = "No variable sections found (expected 'Variável -' markers)."
        raise ValueError(msg)

    sections: dict[str, pd.DataFrame] = {}
    for i, start_idx in enumerate(starts):
        end_idx = starts[i + 1] if i + 1 < len(starts) else len(df)
        label_match = _VARIABLE_PATTERN.match(str(df.iat[start_idx, 0]))
        if not label_match:
            continue
        variable_slug = _slugify_variable(label_match.group(1))
        if variable_slug is None:
            continue
        section_df = _extract_section(df, start_idx, end_idx, variable_slug)
        sections[variable_slug] = section_df
        logger.info(
            "Extracted section %s: %d rows, %d columns",
            variable_slug,
            len(section_df),
            len(section_df.columns),
        )

    missing = set(VARIABLE_MARKERS) - set(sections)
    if missing:
        msg = f"Missing expected variable sections: {sorted(missing)}"
        raise ValueError(msg)

    return sections
