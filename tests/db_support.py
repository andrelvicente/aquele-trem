"""Database fixtures shared by tests/db and tests/rag.

Imported from each package conftest. pytest 8+ rejects ``pytest_plugins`` in
nested conftest files, so these fixtures are not loaded as a plugin.
"""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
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

TEST_DATABASE_NAME = "aquele_trem_test"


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


POSTGRES_SKIP_REASON = "PostgreSQL unavailable — start docker compose and set DATABASE_URL"


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip database tests when PostgreSQL is not reachable.

    ``pytestmark`` on a conftest is ignored by pytest, so the skip is applied
    here for every test that requests a database fixture.
    """
    del config
    if postgres_available():
        return
    skip = pytest.mark.skip(reason=POSTGRES_SKIP_REASON)
    db_fixtures = {"db_engine", "db_session", "pam_parquet_path"}
    for item in items:
        if db_fixtures.intersection(getattr(item, "fixturenames", ())):
            item.add_marker(skip)


def test_database_url(owner_url: str) -> str:
    """Point pytest at aquele_trem_test so the development database is not truncated."""
    parsed = make_url(owner_url)
    if not parsed.drivername.startswith("postgresql"):
        return owner_url
    if parsed.database == TEST_DATABASE_NAME:
        return owner_url

    admin_engine = create_engine(parsed.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": TEST_DATABASE_NAME},
            ).scalar()
            if exists is None:
                connection.execute(text(f"CREATE DATABASE {TEST_DATABASE_NAME}"))
    finally:
        admin_engine.dispose()
    return parsed.set(database=TEST_DATABASE_NAME).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def db_engine() -> Generator[Engine, None, None]:
    """Provide a database engine and ensure migrations are applied."""
    url = test_database_url(get_database_url())
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
    get_engine.cache_clear()
    engine = get_engine(url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    yield engine
    engine.dispose()
    get_engine.cache_clear()
    if previous is None:
        os.environ.pop("DATABASE_URL", None)
    else:
        os.environ["DATABASE_URL"] = previous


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
