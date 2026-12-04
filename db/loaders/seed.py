"""Idempotent seed loaders for reference tables."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from db.constants import CULTURA_SEED
from db.models import Cultura

logger = logging.getLogger(__name__)


def seed_culturas(session: Session) -> dict[str, int]:
    """Insert crop reference rows and return slug-to-id mapping."""
    records = [{"slug": slug, "nome_display": nome} for slug, nome in CULTURA_SEED]
    stmt = insert(Cultura).values(records)
    stmt = stmt.on_conflict_do_update(
        index_elements=["slug"],
        set_={"nome_display": stmt.excluded.nome_display},
    )
    session.execute(stmt)
    session.flush()

    rows = session.execute(select(Cultura.id, Cultura.slug)).all()
    mapping = {slug: cultura_id for cultura_id, slug in rows}
    logger.info("Seeded %d culturas", len(mapping))
    return mapping
