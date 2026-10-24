"""Tests for clustering run selection."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.queries.clusters import get_cluster_run_ids, get_latest_run_id
from db.models import Cluster, Cultura, Municipio

_OLDER_LEXICALLY_GREATER = uuid.UUID("ffffffff-ffff-ffff-ffff-ffffffffffff")
_NEWER_LEXICALLY_SMALLER = uuid.UUID("00000000-0000-0000-0000-000000000001")


def test_latest_run_follows_row_id_not_uuid_order(db_session: Session) -> None:
    """A run inserted later wins even when its UUID sorts first."""
    cultura = Cultura(slug="soja", nome_display="Soja (em grão)")
    municipio = Municipio(nome="Patos de Minas", estado="MG")
    db_session.add_all([cultura, municipio])
    db_session.flush()

    db_session.add(
        Cluster(
            municipio_id=municipio.id,
            cultura_id=cultura.id,
            algoritmo="kmeans",
            cluster_id=0,
            cluster_nome="antigo",
            run_id=_OLDER_LEXICALLY_GREATER,
        )
    )
    db_session.flush()
    db_session.add(
        Cluster(
            municipio_id=municipio.id,
            cultura_id=cultura.id,
            algoritmo="kmeans",
            cluster_id=1,
            cluster_nome="novo",
            run_id=_NEWER_LEXICALLY_SMALLER,
        )
    )
    db_session.flush()

    latest = get_latest_run_id(db_session, cultura_slug="soja", algoritmo="kmeans")
    ordered = get_cluster_run_ids(db_session, cultura_slug="soja", algoritmo="kmeans")
    assert latest == _NEWER_LEXICALLY_SMALLER
    assert ordered == [_NEWER_LEXICALLY_SMALLER, _OLDER_LEXICALLY_GREATER]
