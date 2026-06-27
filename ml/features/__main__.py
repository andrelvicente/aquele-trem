"""CLI entrypoint for ML feature engineering."""

from __future__ import annotations

import argparse
import logging

from db.session import get_session
from ml.features.loader import load_features


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compute and persist ML features into features_ml.",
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
    """Run feature computation and database upsert."""
    parser = _build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    with get_session() as session:
        count = load_features(session, validate=not args.no_validate)

    logging.getLogger(__name__).info("Feature load complete: %d rows", count)


if __name__ == "__main__":
    main()
