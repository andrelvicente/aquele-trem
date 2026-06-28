"""CLI entrypoint for municipality clustering."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from db.session import get_session
from ml.clustering.constants import OUTPUT_DIR, TARGET_ESTADO
from ml.clustering.loader import run_clustering


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Cluster MG municipalities by crop profile and persist to clusters.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Directory for report.json and Plotly HTML visualizations",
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

    with get_session() as session:
        report = run_clustering(
            session,
            output_dir=args.output_dir,
            estado=args.estado,
        )

    logging.getLogger(__name__).info(
        "Clustering complete: run_id=%s, rows=%d, report=%s",
        report["run_id"],
        report["rows_persisted"],
        report.get("report_path"),
    )


if __name__ == "__main__":
    main()
