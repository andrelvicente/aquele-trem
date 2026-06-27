"""SQLAlchemy declarative base and engine factory."""

from __future__ import annotations

from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase

from db.config import get_database_url


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


@lru_cache(maxsize=1)
def get_engine(database_url: str | None = None) -> Engine:
    """Return a cached SQLAlchemy engine using DATABASE_URL from the environment."""
    url = database_url or get_database_url()
    return create_engine(url, pool_pre_ping=True)
