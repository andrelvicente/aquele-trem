"""ETL and database crop slugs stay one set."""

from __future__ import annotations

from db.constants import CULTURA_SEED
from etl.constants import TARGET_CROPS


def test_etl_and_db_share_the_same_crop_slugs() -> None:
    assert {slug for slug, _display in CULTURA_SEED} == set(TARGET_CROPS)
