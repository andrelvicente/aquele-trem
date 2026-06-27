"""CLI entrypoint for database loaders."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from db.constants import DEFAULT_PARQUET_PATH
from db.loaders.pam import load_pam_parquet
from db.session import get_session


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Load PAM Parquet data into PostgreSQL.")
    parser.add_argument(
        "--parquet",
        type=Path,
        default=Path(DEFAULT_PARQUET_PATH),
        help="Path to pam_sudeste.parquet",
    )
    parser.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip expected row-count validation",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser


def main() -> None:
    """Run idempotent PAM load."""
    parser = _build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    with get_session() as session:
        counts = load_pam_parquet(
            session,
            parquet_path=args.parquet,
            validate=not args.no_validate,
        )

    logging.getLogger(__name__).info("Load complete: %s", counts)


if __name__ == "__main__":
    main()
