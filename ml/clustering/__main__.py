"""CLI entrypoint for municipality clustering."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from db.session import get_session
from ml.clustering.constants import (
    CLUSTERING_FEATURE_COLUMNS,
    OUTPUT_DIR,
    RELATIVE_FEATURE_COLUMNS,
    TARGET_ESTADO,
)
from ml.clustering.loader import run_clustering

RELATIVE_OUTPUT_DIR = Path("data/processed/clustering-relative")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Cluster MG municipalities by crop profile and persist to clusters.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for report.json and Plotly HTML visualizations",
    )
    parser.add_argument(
        "--feature-set",
        choices=("full", "relative"),
        default="full",
        help="full keeps the six features; relative uses produtividade, CAGR and CV",
    )
    parser.add_argument(
        "--persist",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Write clusters. Relative runs skip the upsert unless --persist is set",
    )
    parser.add_argument(
        "--estado",
        default=TARGET_ESTADO,
        help="State filter for municipalities (default: MG)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser


def main() -> None:
    """Run clustering pipeline and database upsert."""
    parser = _build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    feature_columns = (
        RELATIVE_FEATURE_COLUMNS if args.feature_set == "relative" else CLUSTERING_FEATURE_COLUMNS
    )
    if args.output_dir is not None:
        output_dir = args.output_dir
    elif args.feature_set == "relative":
        output_dir = RELATIVE_OUTPUT_DIR
    else:
        output_dir = OUTPUT_DIR
    persist = args.persist if args.persist is not None else args.feature_set == "full"

    with get_session() as session:
        report = run_clustering(
            session,
            output_dir=output_dir,
            estado=args.estado,
            feature_columns=feature_columns,
            persist=persist,
        )

    logging.getLogger(__name__).info(
        "Clustering complete: run_id=%s, rows=%d, report=%s",
        report["run_id"],
        report["rows_persisted"],
        report.get("report_path"),
    )


if __name__ == "__main__":
    main()
