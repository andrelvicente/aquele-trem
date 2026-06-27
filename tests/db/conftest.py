"""Shared fixtures for database tests."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from alembic import command  # type: ignore[attr-defined]
from db.base import get_engine
from db.config import get_database_url
from db.constants import DEFAULT_PARQUET_PATH
from db.session import get_session_factory

TRUNCATE_TABLES = (
    "producao_agricola",
    "documentos_rag",
    "features_ml",
    "clusters",
    "predicoes",
    "municipios",
    "culturas",
)


def postgres_available() -> bool:
    """Return True when DATABASE_URL points to a reachable PostgreSQL instance."""
    url = get_database_url()
    if not url.startswith("postgresql"):
        return False
    try:
        engine = create_engine(url, pool_pre_ping=True)
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not postgres_available(),
    reason="PostgreSQL unavailable — start docker compose and set DATABASE_URL",
)


@pytest.fixture(scope="session")
def db_engine() -> Generator[Engine, None, None]:
    """Provide a database engine and ensure migrations are applied."""
    get_engine.cache_clear()
    engine = get_engine()
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    yield engine
    engine.dispose()
    get_engine.cache_clear()


@pytest.fixture
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    """Yield a clean database session with empty core tables."""
    factory = get_session_factory(db_engine)
    session = factory()
    truncate_sql = f"TRUNCATE TABLE {', '.join(TRUNCATE_TABLES)} RESTART IDENTITY CASCADE"
    session.execute(text(truncate_sql))
    session.commit()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture(scope="session")
def pam_parquet_path() -> Path:
    """Return path to processed PAM Parquet or skip when missing."""
    path = Path(DEFAULT_PARQUET_PATH)
    if not path.exists():
        pytest.skip(f"Parquet not found: {path}")
    return path
