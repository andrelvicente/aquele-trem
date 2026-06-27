"""ETL pipeline orchestrator for IBGE PAM SIDRA 5457."""

from __future__ import annotations

import argparse
import logging
from functools import reduce
from pathlib import Path

import pandas as pd

from etl.constants import (
    DEFAULT_OUTPUT_DIR,
    DEFAULT_RAW_PATH,
    LOCATION_COL,
    OUTPUT_COLUMNS,
    OUTPUT_PARQUET,
    OUTPUT_QUALITY_REPORT,
    VARIABLE_MARKERS,
)
from etl.extractors.sidra_5457 import extract_sections
from etl.loaders.parquet_writer import write_parquet, write_quality_report
from etl.transformers.pivot import wide_to_long
from etl.transformers.region_filter import filter_sudeste
from etl.transformers.sentinels import replace_sentinels

logger = logging.getLogger(__name__)

MERGE_KEYS = ["estado", "municipio", "ano", "cultura"]


def _process_variable_section(section_df: pd.DataFrame, variable_name: str) -> pd.DataFrame:
    """Apply sentinel replacement, region filter, and pivot for one variable section."""
    cleaned = replace_sentinels(section_df)
    regional = filter_sudeste(cleaned, location_col=LOCATION_COL)
    return wide_to_long(regional, variable_name=variable_name)


def _merge_variables(long_frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Outer-merge all variable long frames on natural key."""
    ordered_vars = [name for name in VARIABLE_MARKERS if name in long_frames]
    if not ordered_vars:
        return pd.DataFrame()

    frames = [long_frames[name] for name in ordered_vars]
    return reduce(
        lambda left, right: left.merge(right, on=MERGE_KEYS, how="outer"),
        frames,
    )


def run_pipeline(
    raw_path: Path | str = DEFAULT_RAW_PATH,
    out_dir: Path | str = DEFAULT_OUTPUT_DIR,
) -> pd.DataFrame:
    """Run the full ETL pipeline and write Parquet + quality report."""
    raw_path = Path(raw_path)
    out_dir = Path(out_dir)

    logger.info("Starting ETL pipeline: %s -> %s", raw_path, out_dir)
    sections = extract_sections(raw_path)

    long_frames = {
        name: _process_variable_section(section_df, name) for name, section_df in sections.items()
    }
    result = _merge_variables(long_frames)
    result = result[list(OUTPUT_COLUMNS)]

    parquet_path = out_dir / OUTPUT_PARQUET
    report_path = out_dir / OUTPUT_QUALITY_REPORT
    write_parquet(result, parquet_path)
    report = write_quality_report(result, report_path)

    logger.info(
        "Pipeline complete: %d rows, %d states, duplicates=%d",
        len(result),
        len(report.get("states", {})),
        report.get("duplicate_keys", 0),
    )
    return result


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run IBGE PAM SIDRA 5457 ETL pipeline.")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(DEFAULT_RAW_PATH),
        help="Path to raw SIDRA CSV",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(DEFAULT_OUTPUT_DIR),
        help="Directory for processed Parquet and quality report",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser


def main() -> None:
    """CLI entrypoint."""
    parser = _build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    run_pipeline(raw_path=args.input, out_dir=args.output_dir)


if __name__ == "__main__":
    main()
