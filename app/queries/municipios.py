"""Municipality query helpers."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants import TARGET_ESTADO
from db.models import Municipio


def get_municipios_mg(session: Session) -> list[tuple[int, str]]:
    """Return MG municipalities as (id, nome) pairs ordered by name."""
    rows = session.execute(
        select(Municipio.id, Municipio.nome)
        .where(Municipio.estado == TARGET_ESTADO)
        .order_by(Municipio.nome)
    ).all()
    return [(int(row.id), str(row.nome)) for row in rows]
