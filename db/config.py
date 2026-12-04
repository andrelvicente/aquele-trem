"""Database connection configuration."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

from sqlalchemy.engine import make_url

APP_ROLE_NAME = "aquele_trem_app"
APP_ROLE_PASSWORD = "aquele_trem_app"


def load_dotenv(path: Path | None = None) -> None:
    """Load key=value pairs from .env without overriding existing env vars."""
    env_path = path or Path(".env")
    if not env_path.is_file():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def get_database_url() -> str:
    """Resolve PostgreSQL URL from env, .env file, or POSTGRES_* defaults."""
    load_dotenv()

    explicit_url = os.getenv("DATABASE_URL")
    if explicit_url:
        return explicit_url

    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DB", "aquele_trem")
    return f"postgresql://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{database}"


def get_app_database_url() -> str:
    """URL for Streamlit and RAG query. It is not the migration role."""
    load_dotenv()
    explicit_url = os.getenv("DATABASE_URL_APP")
    if explicit_url:
        return explicit_url
    owner = make_url(get_database_url())
    return owner.set(username=APP_ROLE_NAME, password=APP_ROLE_PASSWORD).render_as_string(
        hide_password=False
    )
